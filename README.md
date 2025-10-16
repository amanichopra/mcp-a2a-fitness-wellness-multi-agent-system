# Health/Fitness Agent Multi-Agent System

This is the code for the workshop I delivered on demystifiyng MCP/A2A and using them to building a multi-agent system for health & fitness coaching. Link to the video [here](https://www.youtube.com/watch?v=ki-4CHTT8O8).

## Project Structure

```text
WELLNESS-TRACKING-SYSTEM/
├── agents/                             # Contains agents responsible for data collection and processing
│   ├── data_collection_agent/          # Main data collection logic
│   │   ├── mcp_clients/                # Clients for connecting to MCP servers
│   │   │   └── client.py               # Handles client-side communication
│   │   ├── mcp_servers/                # MCP server implementations
│   │   │   ├── hana.py                 # Connects to SAP HANA for data retrieval
│   │   │   └── agent.py                # Core MCP server agent logic
│   │   └── host_agent/                 # Host-side coordination agent
│   │       └── agent.py                # Manages communication with host application
│   └── __pycache__/                    # Compiled Python cache files
│
├── common/                             # Shared modules and interfaces
│   ├── a2a/                            # Agent-to-agent communication layer
│   │   ├── client.py                   # Client implementation for A2A messaging
│   │   ├── server.py                   # Server for A2A communication
│   │   ├── types.py                    # Shared type definitions for A2A protocol
│   │   └── __init__.py
│   └── __pycache__/
│
├── data/                               # Sample data and datasets
│   ├── fitness_activity.csv            # Fitness activity sample data
│   └── sleep_recovery.csv              # Sleep recovery sample data
│
├── host_app/                           # Host application entrypoint
│   ├── app.py                          # Main application logic for the host
│   └── __init__.py
│
├── .env                                # Environment variables
├── .python-version                     # Python version configuration
├── load_hana.ipynb                     # Notebook for loading SAP HANA data from files in `data/`
├── main.py                             # Root script to spin up all agents at once
├── Makefile                            # Command shortcuts for build/run tasks
├── pyproject.toml                      # Project configuration and dependencies
├── README.md                           # Project documentation
├── requirements.txt                    # Python dependencies
├── run_host_app.py                     # Scri
```

## Environment Setup

1. Ensure the `.env` in the root is populated with values below. Replace the placeholders with your credentials for SAP AI Core and SAP HANA.

```bash
HANA_HOST='...'
HANA_PORT='...'
HANA_USER='...'
HANA_PASSWORD='...'
AICORE_AUTH_URL='...'
AICORE_CLIENT_ID='...'
AICORE_CLIENT_SECRET='...'
AICORE_RESOURCE_GROUP='...'
AICORE_BASE_URL='...'
```

2. Run `uv sync` to install requirements from `uv.lock`.
3. To test the HANA MCP server with Claude Desktop, run `make run-data-collection-agent-hana-mcp-server` followed by `make add-data-collection-agent-mcp-server-claude-desktop` to register the server in your Claude Desktop config. For example, `~/Library/Application Support/Claude/claude_desktop_config.json` will look below. Note, that you can also use `make run-mcp-inspector` to test the MCP server before connecting to Claude Desktop.

```json
{
  "mcpServers": {
    "hana-mcp-server": {
      "command": "~/.local/bin/uv",
      "args": [
        "run",
        "--with",
        "fastmcp",
        "--with-requirements",
        "~/Documents/Code/wellness-tracking-system/requirements.txt",
        "fastmcp",
        "run",
        "~/Documents/Code/wellness-tracking-system/data_collection_agent/mcp_servers/hana.py:app"
      ],
      "env": {
        "HANA_HOST": "...",
        "HANA_PORT": "...",
        "HANA_USER": "...",
        "HANA_PASSWORD": "..."
      },
      "transport": "stdio",
      "type": null,
      "cwd": null,
      "timeout": null,
      "description": null,
      "icon": null,
      "authentication": null
    }
  }
}
```

4. To run the MCP client to test a custom setup without Claude Desktop as the host application, run `make run-data-collection-agent-hana-mcp-client`. You can interact with the agent via this CLI.
5. To run the A2A servers, you can kill the MCP server and client, as the A2A client in the data collection agent will spin up the MCP server again. 
6. Run `make run_data_collecition_agent_a2a_server` and `make run_host_agent_a2a_server` to spin up each A2A server. Then, run the UI with `run_host_app` and visit `http://localhost:7860` to access the UI. 

