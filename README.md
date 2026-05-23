# LangChain DeepAgents Server

一个使用 LangChain 和 LangGraph 构建的 AI Agent 服务器。

## 功能特性

- 🤖 **ReAct Agent**: 基于 LangGraph 的 ReAct 模式智能代理
- 🛠️ **多工具支持**: 内置计算器、天气查询、时间获取、网络搜索等工具
- 🌐 **RESTful API**: 使用 FastAPI 提供完整的 REST 接口
- 📚 **自动文档**: 内置 Swagger UI 文档界面
- 🔗 **会话管理**: 支持多轮对话和会话跟踪

## 安装依赖

```bash
pip install langchain langgraph fastapi uvicorn python-dotenv langchain-openai
```

## 配置

设置环境变量（可选）：

```bash
export OPENAI_API_KEY="your-api-key-here"
export HOST="0.0.0.0"
export PORT="8000"
```

## 运行服务器

```bash
python deepagents_server.py
```

或者使用 uvicorn 直接运行：

```bash
uvicorn deepagents_server:app --host 0.0.0.0 --port 8000 --reload
```

## API 端点

### 1. 健康检查
```bash
GET /health
```

### 2. 列出所有工具
```bash
GET /tools
```

### 3. 与 Agent 对话
```bash
POST /chat
Content-Type: application/json

{
    "message": "北京今天的天气怎么样？",
    "conversation_id": "session-123"  // 可选，用于多轮对话
}
```

### 4. 直接调用工具
```bash
POST /tools/invoke
Content-Type: application/json

{
    "tool_name": "calculator",
    "arguments": {"expression": "2 + 2 * 3"}
}
```

## 示例用法

### 使用 curl 测试

```bash
# 健康检查
curl http://localhost:8000/health

# 获取工具列表
curl http://localhost:8000/tools

# 与 Agent 对话
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "计算 123 * 456 的结果"}'

# 直接调用天气工具
curl -X POST http://localhost:8000/tools/invoke \
  -H "Content-Type: application/json" \
  -d '{"tool_name": "get_weather", "arguments": {"city": "Beijing"}}'
```

### 使用 Python 客户端

```python
import requests

# 与 Agent 对话
response = requests.post(
    "http://localhost:8000/chat",
    json={"message": "现在几点了？"}
)
print(response.json())
```

## 访问 API 文档

启动服务器后，访问以下地址查看交互式 API 文档：

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 自定义工具

在 `deepagents_server.py` 中添加新的工具函数：

```python
@tool
def my_custom_tool(param1: str, param2: int) -> str:
    """
    描述你的工具功能。
    
    Args:
        param1: 参数 1 的描述
        param2: 参数 2 的描述
    
    Returns:
        返回结果的描述
    """
    # 实现你的逻辑
    return f"Result: {param1}, {param2}"

# 将新工具添加到 tools 列表
tools.append(my_custom_tool)
```

## 架构说明

```
┌─────────────────┐
│   FastAPI       │
│   Server        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   ReAct Agent   │
│   (LangGraph)   │
└────────┬────────┘
         │
    ┌────┴────┬──────────┬──────────┐
    ▼         ▼          ▼          ▼
┌───────┐ ┌───────┐ ┌───────┐ ┌───────┐
│ Time  │ │ Calc  │ │Weather│ │ Search│
│ Tool  │ │ Tool  │ │ Tool  │ │ Tool  │
└───────┘ └───────┘ └───────┘ └───────┘
```

## 注意事项

1. **API Key**: 默认使用占位符 API key，生产环境请设置真实的 OpenAI API key
2. **Mock 工具**: 天气和网络搜索工具是模拟实现，生产环境应接入真实 API
3. **安全性**: 计算器工具做了基本的安全限制，但仍需注意输入验证

## License

MIT
