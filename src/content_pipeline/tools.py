from langchain_core.tools import BaseTool, tool


def make_read_brief(brief: str) -> BaseTool:
    @tool(
        "read_brief",
        description=(
            "Baca isi Brief Episode ini secara utuh. Panggil sebelum merangkum, "
            "mengutip, atau menilai kelengkapan Brief."
        ),
    )
    def read_brief() -> str:
        return brief

    return read_brief
