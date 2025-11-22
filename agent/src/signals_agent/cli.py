# agent/src/signals_agent/cli.py

"""
Command-line interface for the Signals Agent.

DESIGN DECISION: Two modes
1. Interactive mode (default)
2. Single query mode - quick answers

Uses Rich library for beautiful terminal output.
"""

import sys
from rich.console import Console
from rich.prompt import Prompt
from rich.panel import Panel
from rich.markdown import Markdown
from rich.table import Table
from signals_agent.agent import Agent


console = Console()


def main():
    """
    Main CLI entry point.
    
    DESIGN DECISION: Mode selection
    - No args → interactive mode
    - Args provided → single query mode
    """
    if len(sys.argv) > 1:
        # Single query mode
        query = " ".join(sys.argv[1:])
        run_single_query(query)
    else:
        # Interactive mode
        run_interactive()


def run_single_query(query: str):
    """
    Run a single query and exit.
    
    Use case: Scripting, quick answers
    
    Args:
        query: User's question
        
    Example:
        $ signals-agent "What is user abc123's cart value?"
        User abc123 has $299.99 in their cart.
    """
    try:
        agent = Agent()
        result = agent.run(query)
        
        # Print answer
        console.print(result.answer)
        
        # Exit with appropriate code
        sys.exit(0 if result.success else 1)
        
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)


def run_interactive():
    """
    Run in interactive mode.
    
    Use case: Exploration, multiple queries
    
    Provides:
    - Banner and welcome
    - Connection test
    - Available attributes
    - Interactive loop
    - Help command
    - Graceful exit
    """
    # Banner
    console.print(Panel.fit(
        "[bold cyan]Snowplow Signals Agent[/bold cyan]\n"
        "Ask questions about user behavior in real-time",
        border_style="cyan"
    ))
    
    # Initialize agent
    console.print("\n[yellow]Initializing agent...[/yellow]")
    
    try:
        agent = Agent()
    except Exception as e:
        console.print(f"[red]❌ Failed to initialize agent: {e}[/red]")
        console.print("\n[yellow]Check your .env file and ensure credentials are set:[/yellow]")
        console.print("  - ANTHROPIC_API_KEY")
        console.print("  - SNOWPLOW_SIGNALS_API_URL")
        console.print("  - SNOWPLOW_SIGNALS_API_KEY")
        console.print("  - SNOWPLOW_SIGNALS_API_KEY_ID")
        console.print("  - SNOWPLOW_SIGNALS_ORG_ID")
        return
    
    # Test connection
    if not agent.test_connection():
        console.print("\n[red]❌ Failed to connect to Signals API[/red]")
        console.print("[yellow]Check your credentials and try again.[/yellow]")
        return
    
    # Show available attributes
    try:
        attrs = agent.list_available_attributes()
        attr_names = [attr.name for attr in attrs.attributes]
        console.print(f"\n[green]Available attributes:[/green] {', '.join(attr_names)}")
    except Exception:
        pass
    
    # Instructions
    console.print("\n[dim]Type your question or 'help' for examples. Type 'exit' to quit.[/dim]\n")
    
    # Main loop
    while True:
        try:
            # Get user input
            query = Prompt.ask("\n[bold cyan]You[/bold cyan]")
            
            # Handle special commands
            if query.lower() in ['exit', 'quit', 'q']:
                console.print("👋 Goodbye!")
                break
            
            if query.lower() == 'help':
                show_help()
                continue
            
            if query.lower() == 'examples':
                show_examples()
                continue
            
            if not query.strip():
                continue
            
            # Process query
            with console.status("[bold green]Thinking...", spinner="dots"):
                result = agent.run(query)
            
            # Display answer
            console.print(f"\n[bold green]Agent:[/bold green]")
            console.print(Panel(result.answer, border_style="green"))
            
            # Show metadata (optional - can be toggled)
            if result.tools_used:
                console.print(
                    f"[dim]Tools used: {', '.join(result.tools_used)} | "
                    f"Time: {result.execution_time_seconds:.2f}s[/dim]"
                )
            
        except KeyboardInterrupt:
            console.print("\n👋 Goodbye!")
            break
        except Exception as e:
            console.print(f"[red]❌ Error: {e}[/red]")


def show_help():
    """Show help information."""
    help_text = """
## Commands

- **help** - Show this help message
- **examples** - Show example queries
- **exit** - Quit the agent

## Tips

- Be specific with user IDs (e.g., "user abc123")
- Ask for comparisons, analysis, or specific attributes
- Use natural language - the agent will figure it out!
"""
    console.print(Markdown(help_text))


def show_examples():
    """Show example queries."""
    examples_text = """
## Example Queries

### User-Specific Queries
- What is user abc123's cart value?
- How many products has user xyz viewed?
- Show me all data for user abc123
- Analyze behavior for user abc123

### Comparison Queries
- Compare users abc123 and def456
- Compare cart values for users abc123, def456, and ghi789

### Discovery Queries
- What attributes are available?
- What can you tell me about users?

### Analysis Queries
- Analyze user abc123's behavior
- Show me engagement data for user xyz
"""
    console.print(Markdown(examples_text))


if __name__ == "__main__":
    main()