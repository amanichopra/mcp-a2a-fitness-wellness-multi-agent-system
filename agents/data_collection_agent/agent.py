"""
LangGraph Agent with MCP integration for Google A2A Protocol
"""
import asyncio
import os
import uuid
from typing import Any, Dict, List, Optional

from common.a2a import A2ABaseServer
from common.types import (
    AgentCard, Artifact, ArtifactType, Capabilities,
    Message, Skill, Task, TaskState, TextPart
)

# LangGraph + LangChain + MCP imports
from typing_extensions import TypedDict
from typing import Annotated
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from gen_ai_hub.proxy.langchain.openai import ChatOpenAI  
from gen_ai_hub.proxy.core.proxy_clients import get_proxy_client
from langgraph.prebuilt import tools_condition, ToolNode
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import AnyMessage, add_messages
from langgraph.checkpoint.memory import MemorySaver
from langchain_mcp_adapters.tools import load_mcp_tools
from langchain_mcp_adapters.prompts import load_mcp_prompt
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class LangGraphMCPAgent(A2ABaseServer):
    """LangGraph Agent integrated with MCP, served via Google A2A Protocol."""
    
    def __init__(
        self,
        model_name: str = "gpt-5",
        host: str = "localhost",
        port: int = 8010
    ):
        # Define A2A AgentCard
        agent_card = AgentCard(
            name="Data Collection Agent",
            description="An intelligent agent that can connect to a database (SAP HANA) to get data on fitness/wellness metrics like heart rate, blood pressure, activity, etc.",
            url=f"http://{host}:{port}",
            version="1.0.0",
            capabilities=Capabilities(streaming=True, pushNotifications=True),
            defaultInputModes=["text"],
            defaultOutputModes=["text"],
            skills=[
                Skill(
                    id="db_querying",
                    name="Database Querying",
                    description="Queries a DB."
                )
            ]
        )
        super().__init__(agent_card=agent_card)
        
        self.model_name = model_name
        self.host = host
        self.port = port
        self.agent_graph = None  # will be initialized asynchronously
        self.config = {"configurable": {"thread_id": 1234}}

        # MCP server parameters
        BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        hana_server_path = os.path.join(BASE_DIR, "mcp_servers", "hana.py")
        self.server_params = StdioServerParameters(
            command="python",
            args=[hana_server_path],
            env=os.environ.copy(),
        )

    async def initialize_agent(self):
        """Initialize LangGraph pipeline with MCP session."""
        async with stdio_client(self.server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                proxy_client = get_proxy_client("gen-ai-hub")
                llm = ChatOpenAI(proxy_model_name=self.model_name, proxy_client=proxy_client)
                tools = await load_mcp_tools(session)
                llm_with_tools = llm.bind_tools(tools)

                system_prompt = await load_mcp_prompt(session, "system_prompt")
                prompt_template = ChatPromptTemplate.from_messages([
                    ("system", system_prompt[0].content),
                    MessagesPlaceholder("messages")
                ])
                chat_llm = prompt_template | llm_with_tools

                class State(TypedDict):
                    messages: Annotated[List[AnyMessage], add_messages]

                def chat_node(state: State) -> State:
                    state["messages"] = chat_llm.invoke({"messages": state["messages"]})
                    return state

                graph_builder = StateGraph(State)
                graph_builder.add_node("chat_node", chat_node)
                graph_builder.add_node("tool_node", ToolNode(tools=tools))
                graph_builder.add_edge(START, "chat_node")
                graph_builder.add_conditional_edges("chat_node", tools_condition, {
                    "tools": "tool_node",
                    "__end__": END
                })
                graph_builder.add_edge("tool_node", "chat_node")
                self.agent_graph = graph_builder.compile(checkpointer=MemorySaver())

                print("✅ LangGraph MCP Agent initialized successfully.")

    async def handle_task(self, task: Task) -> Task:
        """Handle incoming A2A task with LangGraph processing."""
        # Extract input text
        user_input = None
        if task.status.message and task.status.message.parts:
            for part in task.status.message.parts:
                if hasattr(part, 'text'):
                    user_input = part.text.strip()
                    break
        if not user_input:
            user_input = "No input provided."

        print(f"🧠 Received task: {user_input}")

        # Ensure graph is initialized
        if not self.agent_graph:
            await self.initialize_agent()

        try:
            # Run LangGraph asynchronously
            result = await self.agent_graph.ainvoke({"messages": user_input}, config=self.config)
            response_text = result["messages"][-1].content
        except Exception as e:
            response_text = f"Error during processing: {e}"
            print(f"❌ Error: {e}")

        # Construct A2A response
        response_message = Message(parts=[TextPart(text=response_text)])
        artifact_id = str(uuid.uuid4())
        artifact = Artifact(
            id=artifact_id,
            type=ArtifactType.DOCUMENT,
            name="LangGraph MCP Response",
            description="Response generated via LangGraph with MCP tools",
            content={"response_text": response_text}
        )

        task.status.state = TaskState.COMPLETED
        task.status.message = response_message
        task.artifacts = [artifact]

        return task

    def run(self):
        """Run the agent server via Uvicorn."""
        import uvicorn
        uvicorn.run(self.app, host=self.host, port=self.port)


if __name__ == "__main__":
    agent = LangGraphMCPAgent()
    agent.run()
