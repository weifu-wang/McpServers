# file_helper MCP 工具

解决 shell 特殊字符转义导致文件读写命令解析失败的问题。

一个基于 [MCP (Model Context Protocol)](https://modelcontextprotocol.io/) 的本地文件系统操作服务，通过 stdio 与 AI 客户端（Cline、Claude Desktop、Claude Code 等）通信，让 AI 助手可以在用户授权的目录范围内读写文件、管理目录。

## 权限控制

所有工具调用前都会先做路径权限校验，规则优先级为：**黑名单 > 白名单 > 默认根目录**

- `blacklist_folders`：黑名单目录，命中则直接拒绝，优先级最高
- `allowed_folders`：白名单目录，路径位于其中即放行
- `allow_default_folder` + `default_folder`：允许访问默认根目录（未配置白名单时的兜底范围）

权限配置在 `file_helper_config.json` 中，与 exe 同目录，可自行编辑。

## 工具清单（共 11 个）

### 读取类

| 工具 | 说明 |
|---|---|
| `list_dir(path)` | 列出指定目录下的文件和文件夹内容 |
| `read_file(path)` | 读取文本文件内容 |
| `get_info(path)` | 获取文件/目录信息（是否存在、大小、是否为目录、修改时间） |
| `find_files(root, pattern, recursive=True, max_results=200, exclude_dirs=None)` | 按正则表达式递归查找文件名匹配的文件 |


### 写入类

| 工具 | 说明 |
|---|---|
| `write_file(path, content)` | 写入文本文件（覆盖原内容），目标目录不存在会自动创建 |
| `append_file(path, content)` | 在文件末尾追加内容，目标目录不存在会自动创建 |

### 目录管理

| 工具 | 说明 |
|---|---|
| `create_dir(path)` | 创建目录，支持连带创建父目录 |
| `delete_dir(path)` | 删除空目录（非空目录会报错） |

### 文件操作

| 工具 | 说明 |
|---|---|
| `delete_file(path)` | 删除单个文件 |
| `copy_file(src, dst)` | 复制文件到新路径，源和目标都需在权限范围内 |
| `move_file(src, dst)` | 移动或重命名文件，源和目标都需在权限范围内 |

## 返回格式

所有工具统一返回 JSON 结构：

```json
{ "success": true, ... }
```

或权限拒绝/异常时：

```json
{ "success": false, "error": "错误信息" }
```

## 使用方式

在 MCP 客户端（如 Cline、Claude Desktop、Claude Code）的配置文件中添加：

```json
"file_helper": {
  "command": "D:\\MCPServers\\file_helper\\dist\\file_helper_server.exe",
  "args": []
}
```
