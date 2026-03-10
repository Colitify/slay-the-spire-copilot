@echo off
echo === Slay the Spire Copilot Setup ===
echo.

echo [1/2] Installing Python dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies.
    echo Make sure Python 3.10+ and pip are installed.
    pause
    exit /b 1
)

echo.
echo [2/2] Verifying MCP server can start...
python -c "from mcp.server.fastmcp import FastMCP; print('MCP SDK OK')"
if errorlevel 1 (
    echo ERROR: MCP SDK import failed.
    pause
    exit /b 1
)

echo.
echo === Setup Complete ===
echo.
echo Next steps:
echo 1. Start Slay the Spire with MCPTheSpire mod enabled
echo 2. Run: cd slay-the-spire-copilot ^&^& claude
echo 3. Ask Claude to help you play!
echo.
pause
