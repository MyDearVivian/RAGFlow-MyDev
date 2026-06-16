#
#  Custom Chunking API — standalone chunking without embedding.
#  This file is a custom addition. It is auto-discovered by
#  api/apps/__init__.py and registered under /api/v1 prefix.
#  No upstream files are modified.
#
import json
import logging

from quart import request

from api.apps import login_required
from api.utils.api_utils import (
    add_tenant_id_to_kwargs,
    get_error_argument_result,
    get_error_data_result,
    get_result,
    server_error_response,
)
from api.apps.services import chunking_service


@manager.route("/chunking", methods=["POST"])  # noqa: F821
@login_required
@add_tenant_id_to_kwargs
async def chunk_only(tenant_id: str = None):
    """
    Chunk a document without embedding — returns plain text chunks.

    Accepts a file upload (multipart/form-data) and returns the parsed
    chunk texts. No embedding vectors are computed, no data is stored.

    This is useful when you want to:
    - Preview how a document will be chunked before running the full pipeline
    - Feed chunk texts into an external embedding/RAG system
    - Do custom post-processing on chunks

    Form fields:
        file: (required) The document file to chunk.
        lang: (optional) Language hint: "Chinese" (default) or "English".
        parser_config: (optional) JSON string with parser configuration.
            Supported keys:
            - chunk_token_num (int, default 512)
            - delimiter (str)
            - layout_recognize (str, default "DeepDOC")
            - children_delimiter (str)
            - overlapped_percent (float, 0-1)
            - table_context_size (int)
            - image_context_size (int)

    Returns:
        JSON with "data.chunks" (list) and "data.total" (int).
    """
    # 1. Get uploaded file
    files = await request.files
    file_obj = files.get("file") if files else None
    if not file_obj or not file_obj.filename:
        return get_error_argument_result("Missing file. Upload a file via multipart/form-data with field name 'file'.")

    filename = file_obj.filename
    binary = file_obj.read()

    if not binary:
        return get_error_argument_result("Uploaded file is empty.")

    # 2. Parse optional parameters
    lang = request.args.get("lang", "Chinese")

    parser_config_str = request.args.get("parser_config")
    parser_config = {}
    if parser_config_str:
        try:
            parser_config = json.loads(parser_config_str)
            if not isinstance(parser_config, dict):
                return get_error_argument_result("parser_config must be a JSON object.")
        except json.JSONDecodeError as e:
            return get_error_argument_result(f"Invalid parser_config JSON: {e}")

    # 3. Run chunking
    try:
        result = await chunking_service.chunk_only(
            filename=filename,
            binary=binary,
            parser_config=parser_config,
            lang=lang,
        )
        return get_result(data=result)
    except Exception as e:
        logging.exception("chunk_only failed for file: %s", filename)
        return server_error_response(e)
