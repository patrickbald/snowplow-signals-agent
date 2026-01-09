"""
Attribute Discovery for MCP Server

Implements intelligent discovery of relevant Signals attributes
based on natural language intent context.
"""

from typing import List, Dict, Any, Optional
from signals_agent.signals_client import SignalsClient


class AttributeDiscovery:
    """
    Discovers relevant Signals attributes based on intent context.
    
    This is the "intelligence" layer that maps natural language
    intents to specific Signals attributes.
    """
    
    def __init__(self, client: SignalsClient):
        self.client = client
        
        # Keyword mappings for quick matching
        self.intent_keywords = {
            "cart": ["total_cart_value", "count_add_to_cart"],
            "product": ["count_product_views"],
            "view": ["count_product_views"],
            "purchase": ["count_add_to_cart", "total_cart_value"],
            "engagement": ["count_product_views", "count_add_to_cart"],
            "behavior": ["count_product_views", "count_add_to_cart", "total_cart_value"],
        }
        
        # Parameter mappings (for missing_parameters)
        self.parameter_mappings = {
            "cart_value": ["total_cart_value"],
            "products_viewed": ["count_product_views"],
            "items_in_cart": ["count_add_to_cart"],
            "engagement_level": ["count_product_views", "count_add_to_cart"],
        }
    
    
    async def discover_relevant_attributes(
        self,
        user_id: str,
        intent_context: str,
        missing_parameters: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Discover attributes relevant to intent context.
        
        Returns list of attributes with confidence scores.
        """
        # Get all available attributes
        available = self.client.list_available_attributes()
        all_attributes = {attr.name: attr for attr in available.attributes}
        
        # Score each attribute
        scored_attributes = []
        
        for attr_name, attr_def in all_attributes.items():
            confidence = self._calculate_relevance_score(
                attr_name=attr_name,
                attr_description=attr_def.description,
                intent_context=intent_context,
                missing_parameters=missing_parameters or []
            )
            
            if confidence > 0.3:  # Only include if somewhat relevant
                scored_attributes.append({
                    "name": attr_name,
                    "confidence": confidence,
                    "data_type": attr_def.type,
                    "description": attr_def.description,
                    "last_updated": "recent",  # Could fetch actual timestamp
                })
        
        # Sort by confidence
        scored_attributes.sort(key=lambda x: x["confidence"], reverse=True)
        
        return scored_attributes
    
    
    def _calculate_relevance_score(
        self,
        attr_name: str,
        attr_description: str,
        intent_context: str,
        missing_parameters: List[str]
    ) -> float:
        """
        Calculate how relevant an attribute is to the intent.
        
        Returns confidence score 0.0 - 1.0
        """
        score = 0.0
        intent_lower = intent_context.lower()
        
        # Check for keyword matches in intent
        for keyword, attributes in self.intent_keywords.items():
            if keyword in intent_lower:
                if attr_name in attributes:
                    score += 0.4
        
        # Check for missing parameter matches
        for param in missing_parameters:
            param_lower = param.lower()
            if param_lower in self.parameter_mappings:
                if attr_name in self.parameter_mappings[param_lower]:
                    score += 0.5
        
        # Check for direct attribute name mention
        if attr_name.replace("_", " ") in intent_lower:
            score += 0.3
        
        # Check description similarity (simple word matching)
        desc_words = set(attr_description.lower().split())
        intent_words = set(intent_lower.split())
        word_overlap = len(desc_words & intent_words)
        if word_overlap > 0:
            score += min(0.3, word_overlap * 0.1)
        
        # Cap at 1.0
        return min(1.0, score)
    
    
    def generate_query_suggestions(
        self,
        relevant_attributes: List[Dict[str, Any]],
        missing_parameters: List[str]
    ) -> List[str]:
        """
        Generate natural language suggestions for queries.
        
        Example output:
        ["Query total_cart_value to infer budget",
         "Query count_product_views to understand engagement"]
        """
        suggestions = []
        
        for attr in relevant_attributes[:3]:  # Top 3 only
            if attr["confidence"] > 0.6:
                # Map to missing parameters if possible
                for param in missing_parameters:
                    if self._maps_to_parameter(attr["name"], param):
                        suggestions.append(
                            f"Query {attr['name']} to infer {param} "
                            f"(confidence: {attr['confidence']:.2f})"
                        )
                        break
                else:
                    suggestions.append(
                        f"Query {attr['name']} for context "
                        f"(confidence: {attr['confidence']:.2f})"
                    )
        
        return suggestions
    
    
    def _maps_to_parameter(self, attr_name: str, parameter: str) -> bool:
        """Check if attribute maps to a missing parameter."""
        param_lower = parameter.lower()
        if param_lower in self.parameter_mappings:
            return attr_name in self.parameter_mappings[param_lower]
        return False