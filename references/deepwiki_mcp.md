# DeepWiki MCP Usage Guide

## Current Status

**✅ DeepWiki MCP is accessible**
- URL: `https://mcp.deepwiki.com/mcp`
- Protocol version: 2024-11-05
- Service version: 2.14.3

## Usage Methods

### Python Implementation (Verified Working)

```python
import json
import urllib.request
import ssl

DEEPWIKI_URL = "https://mcp.deepwiki.com/mcp"

def send_mcp_request(method: str, params: dict):
    """Send MCP request and parse SSE response"""
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": method,
        "params": params
    }

    data = json.dumps(payload).encode('utf-8')
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE

    req = urllib.request.Request(
        DEEPWIKI_URL,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Accept": "text/event-stream, application/json"
        }
    )

    with urllib.request.urlopen(req, data=data, timeout=120, context=context) as response:
        content = response.read().decode('utf-8')
        return parse_sse_response(content)


def parse_sse_response(content: str):
    """Parse SSE response"""
    results = []
    for line in content.split('\n'):
        if line.startswith('data: '):
            data = line[6:]
            if data == '[DONE]':
                break
            try:
                chunk = json.loads(data)
                if 'result' in chunk:
                    results.append(chunk['result'])
            except json.JSONDecodeError:
                pass
    return results


# Usage Examples
topics = send_mcp_request("tools/call", {
    "name": "read_wiki_structure",
    "arguments": {"repoName": "owner/repo"}
})

content = send_mcp_request("tools/call", {
    "name": "read_wiki_contents",
    "arguments": {"repoName": "owner/repo"}
})

answer = send_mcp_request("tools/call", {
    "name": "ask_question",
    "arguments": {"repoName": "owner/repo", "question": "What are the core features of this project?"}
})
```

## Available Tools

| Tool | Description | Returns |
|------|-------------|---------|
| `read_wiki_structure` | Get documentation structure | Section list |
| `read_wiki_contents` | Get full documentation | Markdown content |
| `ask_question` | Ask repository a question | AI answer |

## Output Examples

### Documentation Structure
```json
[
  {
    "content": "Available pages for owner/repo:\n\n- 1 Overview\n  - 1.1 Key Concepts\n  - 1.2 Quick Start\n- 2 Installation\n..."
  }
]
```

### Documentation Content
```markdown
# Page: Overview

# Overview

<details>
<summary>Relevant source files</summary>

- README.md
- package.json
...
</details>

## Project Overview
...
```

## Important Notes

1. **Must use SSE parsing**: Server returns SSE stream, need to parse `data:` lines
2. **Handle `[DONE]` terminator**: Stop parsing after receiving it
3. **SSL verification**: Properly handle certificates in production
4. **Timeout setting**: Recommend 120+ seconds, documentation may be large
5. **Save to workspace**: Save results after each call for AI reference
