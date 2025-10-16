import asyncio
from typing import Optional
from contextlib import AsyncExitStack
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from gen_ai_hub.proxy.native.openai import chat
import os
import traceback
from dotenv import load_dotenv
import json

load_dotenv(override=True)

class MCPClient:
    def __init__(self):
        # Initialize session and client objects
        self.session: Optional[ClientSession] = None
        self.exit_stack = AsyncExitStack()

    async def connect_to_server(self, server_script_path: str):
        """Connect to an MCP server
        
        Args:
            server_script_path: Path to the server script (.py or .js)
        """
        is_python = server_script_path.endswith('.py')
        is_js = server_script_path.endswith('.js')
        if not (is_python or is_js):
            raise ValueError("Server script must be a .py or .js file")
            
        command = "python" if is_python else "node"
        server_params = StdioServerParameters(
            command=command,
            args=[server_script_path],
            env=os.environ.copy()
        )
        
        stdio_transport = await self.exit_stack.enter_async_context(stdio_client(server_params))
        self.stdio, self.write = stdio_transport
        self.session = await self.exit_stack.enter_async_context(ClientSession(self.stdio, self.write))
        
        await self.session.initialize()
        
        # List available tools
        response = await self.session.list_tools()
        tools = response.tools
        print("\nConnected to server with tools:", [tool.name for tool in tools])

    async def process_query(self, query: str, messages: list = None) -> str:
        """Process a query using SAP generative AI hub and available tools"""
        if not messages:
            messages = [
                {
                    "role": "user",
                    "content": query
                }
            ]

        response = await self.session.list_tools()
        available_tools = [{
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": {
                    "type": "object",
                    "properties": tool.inputSchema.get("properties", {}),
                    "required": tool.inputSchema.get("required", []),
                }
            }
        } for tool in response.tools]

        # Initial gen ai hub API call
        response = chat.completions.create(model_name='gpt-5', messages=messages, tools=available_tools)

        # Process response and handle tool calls
        final_text = []

        for choice in response.choices:
            if choice.message.content:
                final_text.append(choice.message.content)
            elif choice.message.tool_calls:
                for tool in choice.message.tool_calls:
                    
                    tool_name = tool.function.name
                    tool_args = json.loads(tool.function.arguments)
                    
                    # Execute tool call
                    result = await self.session.call_tool(tool_name, tool_args)
                    final_text.append(f"[Result of toolcall {tool_name} with args {tool_args} is: {result.content}]")

                    # Continue conversation with tool results
                    if choice.message.content:
                        messages.append({
                        "role": "assistant",
                        "content": choice.message.content
                        })
                    messages.append({
                        "role": "user", 
                        "content": result.content
                    })

                    # Get next response from Claude
                    response = chat.completions.create(model_name='gpt-5', messages=messages)
                    messages.append({
                        "role": "assistant",
                        "content": response.choices[0].message.content
                    })
                    final_text.append(response.choices[0].message.content)

        return "\n".join(final_text), messages

    async def chat_loop(self):
        """Run an interactive chat loop"""
        print("\nMCP Client Started!")
        print("Type your queries or 'quit' to exit.")
        messages = None
        while True:
            try:
                query = input("\nQuery: ").strip()
                
                if query.lower() == 'quit':
                    break
                    
                response, messages = await self.process_query(query, messages=messages)
                print("\n" + response)
                    
            except Exception as e:
                print(f"\nError: {str(e)}")
                traceback.print_exc()
    
    async def cleanup(self):
        """Clean up resources"""
        await self.exit_stack.aclose()

async def main():
    if len(sys.argv) < 2:
        print("Usage: python client.py <path_to_server_script>")
        sys.exit(1)
        
    client = MCPClient()
    try:
        await client.connect_to_server(sys.argv[1])
        await client.chat_loop()
    finally:
        await client.cleanup()

if __name__ == "__main__":
    import sys
    asyncio.run(main())

    