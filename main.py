"""
Main entry point for the A2A multi-agent system.
"""
import argparse
import asyncio
import os
from dotenv import load_dotenv

from agents.data_collection_agent.agent import LangGraphMCPAgent
from agents.host_agent.agent import HostAgent


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="A2A Multi-Agent System")
    parser.add_argument(
        "--agent",
        choices=["data_collection", "host", "all"],
        default="data_collection",
        help="Agent to run (default: data_collection)"
    )
    parser.add_argument(
        "--host", 
        default="localhost", 
        help="Host to bind to (default: localhost)"
    )
    parser.add_argument(
        "--port", 
        type=int, 
        default=8000, 
        help="Port to bind to (default: 8000)"
    )
    parser.add_argument(
        "--model", 
        default=None, 
        help="Model to use (defaults to MODEL_NAME from .env)"
    )
    parser.add_argument(
        "--base-url",
        default=None,
        help="Base URL for OpenAI-compatible API (defaults to MODEL_BASE_URL from .env)"
    )
    return parser.parse_args()


def main():
    """Run the A2A multi-agent system."""
    # Load environment variables
    load_dotenv()
    
    # Parse command line arguments
    args = parse_args()
    
    # Get API keys and model configuration from environment
    model_name = args.model or os.getenv("MODEL_NAME", "gpt-5")
    
    # Get agent-specific model names from environment
    data_collection_agent_model = args.model or os.getenv("DATA_AGENT_MODEL", model_name)
    
    # Get agent URLs from environment or use defaults
    data_agent_url = os.getenv("DATA_AGENT_URL", "http://localhost:8001")
    
    # Run the requested agent
    if args.agent == "data_collection" or args.agent == "all":
        # Run the Data Analysis Agent
        port = 8001 if args.agent == "all" else args.port
        print(f"Starting Data Analysis Agent on {args.host}:{port}")
        data_agent = LangGraphMCPAgent(
            model_name=data_collection_agent_model,
            host=args.host,
            port=port
        )
        data_agent.run()
        
    elif args.agent == "host":
        # Run the Host Agent
        print(f"Starting Host Agent on {args.host}:{args.port}")
        host_agent = HostAgent(
            host=args.host,
            port=args.port,
            data_collection_agent_url=data_agent_url
        )
        host_agent.run()
        
    else:
        print(f"Agent type '{args.agent}' not recognized")


if __name__ == "__main__":
    main() 