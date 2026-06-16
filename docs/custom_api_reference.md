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

###### API 级参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `file` | file | 是 | - | 要分块的文档文件。文件扩展名决定使用哪个解析器（.pdf → PDF 解析器，.docx → Word 解析器，.md → Markdown 解析器等） |
| `lang` | string | 否 | `"Chinese"` | 影响分词器行为。`"Chinese"` 使用中文分词（jieba），`"English"` 使用英文分词（空格+词干提取）。选错会导致 chunk 边界切分不准确 |
| `parser_config` | JSON string | 否 | `{}` | 控制分块策略的详细参数，见下方 |

###### parser_config 内部参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `chunk_token_num` | int | `512` | **每个 chunk 的目标 token 数**。越大 → chunk 越少但每个更长，检索时上下文更丰富但噪声更多；越小 → chunk 越多但每个更短，检索精度更高但可能丢失上下文。常见取值：128、256、512、1024 |
| `delimiter` | string | `"\n!?。；！？"` | **主分隔符**，用于将文本先按这些符号切分成小段，再合并成 chunk。默认按换行和中英文句号分隔。可以用自定义符号，比如 `"\n\n"` 只按双换行分隔 |
| `layout_recognize` | string | `"DeepDOC"` | **PDF 版面识别引擎**。`"DeepDOC"` 使用内置的 OCR+版面分析（最准但最慢），`"Plain"` 纯文本提取（最快但丢失版面信息），还支持 `"MinerU"`、`"Docling"` 等第三方引擎 |
| `children_delimiter` | string | 无 | **二级分隔符**。在主分隔符切分后，再用这个符号做二次切分。比如主分隔符按段落切，子分隔符按句子切，可以得到更细粒度的 chunk |
| `overlapped_percent` | float | `0` | **相邻 chunk 的重叠比例**（0-1）。比如设为 `0.2` 表示每个 chunk 有 20% 的内容与前一个 chunk 重叠。好处是防止关键信息刚好被切在边界上导致检索不到。通常设 0.1-0.25 |
| `table_context_size` | int | `0` | **表格 chunk 附加的上下文 token 数**。PDF 中的表格被提取后是孤立的，设一个值（如 128）可以在表格 chunk 前面附上周围的正文，帮助理解表格含义 |
| `image_context_size` | int | `0` | **图片 chunk 附加的上下文 token 数**。同理，给图片 chunk 附上周围的文字描述。API 返回的 `image` 字段是 Base64 图片数据 |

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
