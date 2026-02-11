#!/usr/bin/env python3
import asyncio
import json
import subprocess
import sys
import os

async def test_fastmcp():
    """测试FastMCP服务器"""
    env = os.environ.copy()
    env["JENKINS_URL"] = "http://localhost:8080"
    env["JENKINS_USERNAME"] = "test"
    env["JENKINS_PASSWORD"] = "test123"
    env["JENKINS_USE_API_TOKEN"] = "false"
    env["JENKINS_TEST_MODE"] = "true"

    # 启动服务器
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        "-c",
        "from jenkins_mcp.server import mcp; mcp.run()",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env=env,
        cwd="/app/auto-mcp-upload/data/8149"
    )

    try:
        # 发送初始化请求
        init_request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "1.0.0"}
            }
        }

        # 发送请求
        process.stdin.write((json.dumps(init_request) + "\n").encode())
        await process.stdin.drain()

        # 读取响应
        response_line = await asyncio.wait_for(process.stdout.readline(), timeout=10)
        response = json.loads(response_line.decode())

        print("✅ 初始化成功")
        print(f"服务器信息: {response.get('result', {}).get('serverInfo', {})}")

        # 发送initialized通知
        initialized = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized"
        }
        process.stdin.write((json.dumps(initialized) + "\n").encode())
        await process.stdin.drain()

        # 列出工具
        tools_request = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list"
        }
        process.stdin.write((json.dumps(tools_request) + "\n").encode())
        await process.stdin.drain()

        # 读取工具列表响应
        tools_response = await asyncio.wait_for(process.stdout.readline(), timeout=10)
        tools = json.loads(tools_response.decode())

        print(f"\n✅ 工具列表获取成功")
        tools_list = tools.get('result', {}).get('tools', [])
        print(f"工具数量: {len(tools_list)}")
        for tool in tools_list:
            print(f"  - {tool.get('name')}: {tool.get('description')}")

        return len(tools_list) > 0

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        return False
    finally:
        if process:
            process.terminate()
            await process.wait()

if __name__ == "__main__":
    result = asyncio.run(test_fastmcp())
    sys.exit(0 if result else 1)
