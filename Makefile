export-env:
	export $(grep -v '^#' .env | xargs)

run-mcp-inspector:
	npx @modelcontextprotocol/inspector

run-data-collection-agent-hana-mcp-server:
	uv run --with fastmcp fastmcp run data_collection_agent/mcp_servers/hana.py:app

add-data-collection-agent-mcp-server-claude-desktop:
	fastmcp install claude-desktop data_collection_agent/mcp_servers/hana.py:app --with-requirements requirements.txt

run-data-collection-agent-hana-mcp-client:
	uv run data_collection_agent/mcp_clients/client.py data_collection_agent/mcp_servers/hana.py

run_data_collecition_agent_a2a_server:
	uv run main.py --agent data_collection --host localhost --port 8001

run_host_agent_a2a_server:
	uv run --env-file .env main.py --agent host --host localhost --port 8000

run_host_app:
	python run_host_app.py --port 7860


	 