"""LangSmith and the LangGraph client write JSON with `meteorjson`. For the browser there is `orjson`, which has the same functions."""

import orjson

globals().update({name: getattr(orjson, name) for name in dir(orjson) if not name.startswith("__")})
