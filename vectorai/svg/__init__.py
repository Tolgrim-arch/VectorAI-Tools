"""Standard SVG serialization and import utilities."""

from vectorai.svg.exporter import SVG_NS, export_svg, write_svg
from vectorai.svg.importer import (
    import_svg,
    import_svg_file,
    import_svg_file_with_report,
    import_svg_with_report,
)
from vectorai.svg.optimizer import optimize_svg

__all__ = [
    "SVG_NS",
    "export_svg",
    "import_svg",
    "import_svg_file",
    "import_svg_file_with_report",
    "import_svg_with_report",
    "optimize_svg",
    "write_svg",
]
