# signals_agent/user_resolver.py

"""
User identification resolver for Signals Agent.

Tracks users mentioned in conversation and resolves natural language
references to (attribute_key, identifier) tuples needed by Signals API.

DESIGN DECISION: Hybrid confidence-based resolution
- High confidence (>0.85): Transparent resolution
- Medium confidence (0.5-0.85): Claude-aware (Claude sees suggestion)
- Low confidence (<0.5): Claude asks user for clarification

This balances automation with intelligent handling of ambiguity.
"""

import re
from typing import Optional, Tuple, Dict, List
from datetime import datetime
from dataclasses import dataclass, field


@dataclass
class UserContext:
    """Tracks a user mentioned in conversation."""
    attribute_key: str
    identifier: str
    alias: Optional[str] = None
    first_mentioned: datetime = field(default_factory=datetime.now)
    last_mentioned: datetime = field(default_factory=datetime.now)
    mention_count: int = 1


class UserResolver:
    """
    Resolves user identifiers from natural language queries.
    
    Capabilities:
    1. Extract explicit user IDs from queries
    2. Track users mentioned in conversation
    3. Resolve pronouns to previously mentioned users
    4. Discover available attribute keys from Signals
    5. Provide confidence scores for resolutions
    
    Example usage:
        resolver = UserResolver(signals_client)
        await resolver.initialize()  # Discover attribute keys
        
        # User asks: "What is user abc123's cart value?"
        resolution, confidence = resolver.resolve_with_confidence(query)
        # Returns: (("domain_userid", "abc123"), 0.95)
        
        # User asks: "What about their product views?"
        resolution, confidence = resolver.resolve_with_confidence(query)
        # Returns: (("domain_userid", "abc123"), 0.75)  # Same user
    """
    
    def __init__(self, signals_client=None):
        """
        Initialize user resolver.
        
        Args:
            signals_client: Optional SignalsClient for discovering attribute keys
        """
        self.signals_client = signals_client
        self.conversation_users: Dict[str, UserContext] = {}
        self.current_user: Optional[str] = None  # Alias of most recent user
        self.available_attribute_keys: List[str] = []
        
    async def initialize(self):
        """
        Discover available attribute keys from Signals API.
        
        This should be called once on agent startup to learn what
        attribute keys are configured (domain_userid, user_id, etc.)
        """
        if not self.signals_client:
            # Default to common Snowplow attribute keys
            self.available_attribute_keys = [
                'domain_userid',
                'domain_sessionid', 
                'user_id'
            ]
            return
            
        try:
            # Discover from Signals API
            result = self.signals_client.list_available_attributes()
            if result and 'attribute_groups' in result:
                self.available_attribute_keys = list(set(
                    group.get('attribute_key', 'domain_userid') 
                    for group in result['attribute_groups']
                ))
            
            if not self.available_attribute_keys:
                # Fallback if API returns empty
                self.available_attribute_keys = ['domain_userid']
                
        except Exception as e:
            print(f"Warning: Could not discover attribute keys: {e}")
            self.available_attribute_keys = ['domain_userid']
    
    def register_user(
        self, 
        attribute_key: str, 
        identifier: str,
        alias: Optional[str] = None
    ) -> str:
        """
        Register a user in conversation context.
        
        Args:
            attribute_key: Type of identifier (e.g., 'domain_userid')
            identifier: The actual ID value
            alias: Optional friendly name for this user
            
        Returns:
            The alias assigned to this user
            
        Example:
            resolver.register_user('domain_userid', 'abc123', 'customer_1')
            # Later: resolver.get_user('customer_1') -> ('domain_userid', 'abc123')
        """
        # Generate alias if not provided
        if not alias:
            alias = f"user_{len(self.conversation_users) + 1}"
        
        # Check if user already registered
        if alias in self.conversation_users:
            ctx = self.conversation_users[alias]
            ctx.last_mentioned = datetime.now()
            ctx.mention_count += 1
        else:
            # New user
            self.conversation_users[alias] = UserContext(
                attribute_key=attribute_key,
                identifier=identifier,
                alias=alias
            )
        
        # Update current user pointer
        self.current_user = alias
        
        return alias
    
    def resolve_with_confidence(
        self, 
        query: str
    ) -> Tuple[Optional[Tuple[str, str]], float]:
        """
        Attempt to resolve user from query with confidence score.
        
        Args:
            query: Natural language query from user
            
        Returns:
            Tuple of ((attribute_key, identifier), confidence_score)
            confidence_score range: 0.0 (no idea) to 1.0 (certain)
            
        Confidence levels:
            0.90-1.00: Explicit UUID or attribute_key:identifier format
            0.70-0.89: Pronoun reference with recent user in context
            0.30-0.69: Pattern-based guess
            0.00-0.29: No resolution possible
            
        Example:
            # Explicit ID
            resolve("user abc-123...") → (("domain_userid", "abc-123..."), 0.95)
            
            # Pronoun with context
            resolve("what about them?") → (("domain_userid", "abc-123..."), 0.75)
            
            # No resolution
            resolve("show me users") → (None, 0.0)
        """
        # Try explicit extraction (highest confidence)
        if resolution := self._extract_explicit_id(query):
            return (resolution, 0.95)
        
        # Try pronoun resolution (medium-high confidence)
        if self._has_pronoun_reference(query) and self.current_user:
            ctx = self.conversation_users[self.current_user]
            return ((ctx.attribute_key, ctx.identifier), 0.75)
        
        # Try pattern matching (medium confidence)
        if resolution := self._extract_from_pattern(query):
            return (resolution, 0.60)
        
        # No resolution found
        return (None, 0.0)
    
    def resolve(self, query: str) -> Optional[Tuple[str, str]]:
        """
        Simple resolution without confidence (for backward compatibility).
        
        Returns resolution if confidence > 0.5, else None.
        """
        resolution, confidence = self.resolve_with_confidence(query)
        return resolution if confidence > 0.5 else None
    
    def _extract_explicit_id(self, query: str) -> Optional[Tuple[str, str]]:
        """
        Extract explicitly mentioned identifiers.
        
        Patterns matched:
        1. "attribute_key:identifier" → ('attribute_key', 'identifier')
        2. Bare UUID → (default_attribute_key, uuid)
        3. "user UUID" / "session UUID" → infer attribute_key
        """
        # Pattern 1: Explicit format "domain_userid:abc-123"
        explicit_pattern = r'(domain_userid|user_id|domain_sessionid):\s*([0-9a-f\-]+)'
        if match := re.search(explicit_pattern, query, re.IGNORECASE):
            return (match.group(1).lower(), match.group(2))
        
        # Pattern 2: "session UUID" → domain_sessionid
        session_pattern = r'session\s+([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})'
        if match := re.search(session_pattern, query, re.IGNORECASE):
            return ('domain_sessionid', match.group(1))
        
        # Pattern 3: "user UUID" or bare UUID → domain_userid (default)
        uuid_pattern = r'\b([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\b'
        if match := re.search(uuid_pattern, query, re.IGNORECASE):
            return (self._default_attribute_key(), match.group(1))
        
        return None
    
    def _has_pronoun_reference(self, query: str) -> bool:
        """
        Check if query contains pronouns referring to previous user.
        
        Pronouns detected:
        - Personal: they, them, their, theirs
        - Demonstrative: this user, that user, the user
        - Possessive: the same user, same person
        """
        pronouns = [
            # Personal pronouns
            r'\bthey\b', r'\bthem\b', r'\btheir\b', r'\btheirs\b',
            # Demonstrative
            r'\bthis user\b', r'\bthat user\b', r'\bthe user\b',
            # Same reference
            r'\bsame user\b', r'\bsame person\b', r'\bthis person\b'
        ]
        
        query_lower = query.lower()
        return any(re.search(pattern, query_lower) for pattern in pronouns)
    
    def _extract_from_pattern(self, query: str) -> Optional[Tuple[str, str]]:
        """
        Try to extract user from common patterns.
        
        Patterns:
        - "user abc123" → infer attribute_key
        - "customer abc123" → domain_userid
        - References to user aliases
        """
        # Check for user aliases in conversation
        for alias, ctx in self.conversation_users.items():
            if alias.lower() in query.lower():
                return (ctx.attribute_key, ctx.identifier)
        
        # Pattern: "customer/visitor/user <id>"
        customer_pattern = r'(?:customer|visitor|user)\s+([0-9a-z\-]+)'
        if match := re.search(customer_pattern, query, re.IGNORECASE):
            return (self._default_attribute_key(), match.group(1))
        
        return None
    
    def _default_attribute_key(self) -> str:
        """
        Return most common attribute key as default.
        
        Preference order:
        1. domain_userid (most common for web)
        2. user_id (for logged-in users)
        3. First discovered key
        """
        if 'domain_userid' in self.available_attribute_keys:
            return 'domain_userid'
        if 'user_id' in self.available_attribute_keys:
            return 'user_id'
        
        return self.available_attribute_keys[0] if self.available_attribute_keys else 'domain_userid'
    
    def get_disambiguation_prompt(self) -> str:
        """
        Generate helpful prompt when user identifier is ambiguous.
        
        Returns a message explaining what formats are accepted.
        """
        keys_str = ', '.join(self.available_attribute_keys)
        
        return (
            f"I need a user identifier to answer that question. "
            f"You can provide:\n"
            f"- An explicit format: attribute_key:identifier (e.g., domain_userid:abc-123)\n"
            f"- Just a UUID (I'll assume domain_userid)\n"
            f"- Available attribute keys: {keys_str}"
        )
    
    def get_current_user(self) -> Optional[Tuple[str, str]]:
        """Get the most recently mentioned user."""
        if not self.current_user:
            return None
        
        ctx = self.conversation_users.get(self.current_user)
        return (ctx.attribute_key, ctx.identifier) if ctx else None
    
    def clear_context(self):
        """Clear conversation context (for new conversations)."""
        self.conversation_users.clear()
        self.current_user = None
    
    def get_conversation_summary(self) -> str:
        """
        Get summary of users in current conversation.
        
        Useful for debugging or displaying to users.
        """
        if not self.conversation_users:
            return "No users in conversation context"
        
        summary_lines = ["Users in conversation:"]
        for alias, ctx in self.conversation_users.items():
            current_marker = " (current)" if alias == self.current_user else ""
            summary_lines.append(
                f"  {alias}{current_marker}: {ctx.attribute_key}={ctx.identifier} "
                f"(mentioned {ctx.mention_count}x)"
            )
        
        return "\n".join(summary_lines)