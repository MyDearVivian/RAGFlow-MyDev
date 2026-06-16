# Custom API Reference

自定义 API 文档，基于 RAGFlow 二次开发。这些接口不包含在官方仓库中。

---

## CHUNKING

### Chunk document (without embedding)

**POST** `/api/v1/chunking`

解析文档并返回分块文本，**不计算 embedding 向量，不存储数据**。适用于：

- 预览文档分块效果
- 将分块文本接入外部 embedding / RAG 系统
- 对原始分块做自定义后处理

支持的文件格式：PDF、DOCX、XLSX、CSV、TXT、Markdown、HTML、EPUB、PPT、JSON、图片等（与标准流水线一致）。

#### Request

- Method: POST
- URL: `/api/v1/chunking`
- Headers:
  - `Content-Type: multipart/form-data`
  - `Authorization: Bearer <YOUR_API_KEY>`
- Form:
  - `file=@{FILE_PATH}`: **必填**，要分块的文档文件
  - `lang`: `string`, *可选* — 语言提示：`"Chinese"`（默认）或 `"English"`
  - `parser_config`: `string`（JSON）, *可选* — 解析器配置，见下方参数说明

##### Request example

```bash
curl --request POST \
     --url http://{address}/api/v1/chunking \
     --header 'Authorization: Bearer <YOUR_API_KEY>' \
     --form 'file=@/path/to/document.pdf' \
     --form 'lang=Chinese'
```

##### Request example with parser_config

```bash
curl --request POST \
     --url http://{address}/api/v1/chunking \
     --header 'Authorization: Bearer <YOUR_API_KEY>' \
     --form 'file=@/path/to/document.pdf' \
     --form 'lang=Chinese' \
     --form 'parser_config={"chunk_token_num":256,"delimiter":"\\n","layout_recognize":"DeepDOC"}'
```

##### Request parameters

- `file`: (*Form*), `file`, **必填** — 要分块的文档文件
- `lang`: (*Form*), `string`, *可选* — 语言，`"Chinese"`（默认）或 `"English"`，影响分词
- `parser_config`: (*Form*), `string`（JSON）, *可选* — 解析器配置，支持以下 key：
  - `chunk_token_num`: `int`（默认 `512`）— 每个 chunk 的目标 token 数
  - `delimiter`: `string`（默认 `"\n!?。；！？"`）— 分块分隔符
  - `layout_recognize`: `string`（默认 `"DeepDOC"`）— PDF 版面识别引擎
  - `children_delimiter`: `string` — 二级分隔符，用于子分块
  - `overlapped_percent`: `float`（0-1）— 相邻 chunk 的重叠比例
  - `table_context_size`: `int` — 表格 chunk 附加的上下文 token 数
  - `image_context_size`: `int` — 图片 chunk 附加的上下文 token 数

#### Response

Success:

```json
{
  "code": 0,
  "data": {
    "chunks": [
      {
        "index": 0,
        "text": "第一段文本内容...",
        "doc_type": "text",
        "image": ""
      },
      {
        "index": 1,
        "text": "第二段文本内容...",
        "doc_type": "text",
        "image": ""
      }
    ],
    "total": 2
  }
}
```

- `chunks[].index`: chunk 位置（从 0 开始）
- `chunks[].text`: chunk 的文本内容
- `chunks[].doc_type`: `"text"`、`"table"` 或 `"image"`
- `chunks[].image`: Base64 图片数据（仅 image 类型 chunk），否则为空字符串

Failure:

```json
{
  "code": 102,
  "message": "Missing file. Upload a file via multipart/form-data with field name 'file'."
}
```
