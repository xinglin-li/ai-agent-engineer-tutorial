"""LangGraph packs its checkpoints with `ormsgpack`, which does not exist for the browser. This does the same with `msgpack`, which does."""

import msgpack

Ext = msgpack.ExtType
OPT_NON_STR_KEYS = OPT_PASSTHROUGH_DATACLASS = OPT_PASSTHROUGH_DATETIME = OPT_PASSTHROUGH_ENUM = OPT_PASSTHROUGH_UUID = OPT_REPLACE_SURROGATES = 0


class MsgpackEncodeError(TypeError):
    pass


def packb(value, default=None, option=0):
    def other(x):
        return list(x) if type(x) is tuple else default(x)

    try:
        return msgpack.packb(value, default=other, strict_types=True)
    except (TypeError, ValueError, OverflowError) as error:
        raise MsgpackEncodeError(str(error)) from error


def unpackb(data, ext_hook=Ext, option=0):
    return msgpack.unpackb(data, ext_hook=ext_hook, strict_map_key=False)
