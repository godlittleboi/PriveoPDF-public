"""Standalone UNO adapter. Executed by the OS Python inside a private namespace."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess  # nosec B404
import sys
import time
import zipfile
from pathlib import Path

# These paths exist only in the disposable namespace. The writable exchange
# mount is a single file, never the destination or even a host directory.
_ROOT = Path("/tmp")  # noqa: S108  # nosec B108
_PROFILE = _ROOT / "profile"
_RESULT = _ROOT / "result"
_TYPES = {
    "doc": ("text.TextDocument", "writer", "WordDocument"),
    "docx": ("text.TextDocument", "writer", "word/document.xml"),
    "odt": ("text.TextDocument", "writer", "application/vnd.oasis.opendocument.text"),
    "xls": ("sheet.SpreadsheetDocument", "calc", "Workbook"),
    "xlsx": ("sheet.SpreadsheetDocument", "calc", "xl/workbook.xml"),
    "ods": ("sheet.SpreadsheetDocument", "calc", "application/vnd.oasis.opendocument.spreadsheet"),
    "ppt": ("presentation.PresentationDocument", "impress", "PowerPoint Document"),
    "pptx": ("presentation.PresentationDocument", "impress", "ppt/presentation.xml"),
    "odp": (
        "presentation.PresentationDocument",
        "impress",
        "application/vnd.oasis.opendocument.presentation",
    ),
}


def _check_format(source: Path, ext: str, marker: str) -> None:
    if ext in {"doc", "xls", "ppt"}:
        data = source.read_bytes()
        if (
            not data.startswith(bytes.fromhex("D0CF11E0A1B11AE1"))
            or marker.encode("utf-16-le") not in data
            or any(
                name.encode("utf-16-le") in data
                for name in ("_VBA_PROJECT", "VBA", "Macros", "EncryptedPackage")
            )
        ):
            raise ValueError
        return
    with zipfile.ZipFile(source) as archive:
        entries = archive.infolist()
        if (
            len(entries) > 10000
            or sum(entry.file_size for entry in entries) > 256 * 1024**2
            or any(entry.flag_bits & 1 for entry in entries)
            or any(
                name in item.filename.lower()
                for item in entries
                for name in ("vbaproject", "basic/", "scripts/", "externallinks/")
            )
        ):
            raise ValueError
        if ext.startswith("od"):
            if (
                archive.getinfo("mimetype").file_size > 128
                or archive.read("mimetype") != marker.encode()
            ):
                raise ValueError
        elif marker not in archive.namelist() or "[Content_Types].xml" not in archive.namelist():
            raise ValueError


def _profile(region: str) -> None:
    """`region` gives the default date and number formats: 03/12 or 12/03 is another day."""
    if region and not re.fullmatch(r"[a-z]{2,3}-[A-Z]{2}", region):
        raise ValueError
    user = _PROFILE / "user"
    user.mkdir(parents=True)
    (user / "registrymodifications.xcu").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<oor:items xmlns:oor="http://openoffice.org/2001/registry">'
        '<item oor:path="/org.openoffice.Office.Common/Security/Scripting">'
        '<prop oor:name="MacroSecurityLevel" oor:op="fuse"><value>3</value></prop>'
        '<prop oor:name="DisableMacrosExecution" oor:op="fuse"><value>true</value></prop>'
        '<prop oor:name="DisableActiveContent" oor:op="fuse"><value>true</value></prop>'
        '<prop oor:name="BlockUntrustedRefererLinks" oor:op="fuse"><value>true</value></prop>'
        '</item><item oor:path="/org.openoffice.Setup/L10N">'
        f'<prop oor:name="ooSetupSystemLocale" oor:op="fuse"><value>{region}</value></prop>'
        "</item></oor:items>",
        encoding="utf-8",
    )


def _properties(**kwargs):
    import uno  # pyright: ignore[reportMissingImports]

    def property_value(name, value):
        item = uno.createUnoStruct("com.sun.star.beans.PropertyValue")
        item.Name = name
        item.Value = value
        return item

    return tuple(property_value(key, value) for key, value in kwargs.items())


def _desktop(process):
    import uno  # pyright: ignore[reportMissingImports]

    local = uno.getComponentContext()
    resolver = local.ServiceManager.createInstanceWithContext(
        "com.sun.star.bridge.UnoUrlResolver", local
    )
    for _ in range(180):
        if process.poll() is not None:
            break
        try:
            context = resolver.resolve("uno:pipe,name=office;urp;StarOffice.ComponentContext")
        except Exception:
            time.sleep(0.05)
            continue
        # Verify effective policy before opening any untrusted file. A profile
        # ignored by a different LibreOffice build must cause a closed failure.
        provider = context.ServiceManager.createInstanceWithContext(
            "com.sun.star.configuration.ConfigurationProvider", context
        )
        config = provider.createInstanceWithArguments(
            "com.sun.star.configuration.ConfigurationAccess",
            _properties(nodepath="/org.openoffice.Office.Common/Security/Scripting"),
        )
        if any(
            config.getPropertyValue(name) is not True
            for name in (
                "DisableMacrosExecution",
                "DisableActiveContent",
                "BlockUntrustedRefererLinks",
            )
        ):
            raise RuntimeError
        return context.ServiceManager.createInstanceWithContext(
            "com.sun.star.frame.Desktop", context
        )
    raise RuntimeError


def _restrict_sheets(sheets, selected: set[int]) -> None:
    """Calc prints explicit ranges even on hidden sheets. Exclude them twice."""
    count = sheets.getCount()
    if not selected or not selected <= set(range(count)):
        raise ValueError
    for index in range(count):
        if index not in selected:
            sheet = sheets.getByIndex(index)
            if sheet.getPrintAreas():
                sheet.setPrintAreas(())
            if sheet.IsVisible:
                sheet.IsVisible = False

    # Re-read every sheet after all edits: e.g. a protected workbook can
    # silently ignore a change. Never publish on uncertainty.
    if sheets.getCount() != count:
        raise ValueError
    for index in range(count):
        sheet = sheets.getByIndex(index)
        areas = sheet.getPrintAreas()
        if sheet.IsVisible is not (index in selected):
            raise ValueError
        if index not in selected and areas:
            raise ValueError
        if any(area.Sheet != index for area in areas):
            raise ValueError


def _fit_width(doc, sheets, selected: set[int]) -> None:
    """Only change page scaling in the disposable working copy, never print areas."""
    styles = doc.getStyleFamilies().getByName("PageStyles")
    for name in {sheets.getByIndex(i).PageStyle for i in selected}:
        style = styles.getByName(name)
        style.ScaleToPagesX = 1
        style.ScaleToPagesY = 0
        if style.ScaleToPagesX != 1 or style.ScaleToPagesY != 0:
            raise ValueError


def _convert(desktop, source: Path, service: str, family: str, selection: str) -> None:
    import uno  # pyright: ignore[reportMissingImports]

    props = _properties(
        Hidden=True,
        Silent=True,
        ReadOnly=family != "calc" or selection == "inspect",
        AsTemplate=False,
        MacroExecutionMode=uno.getConstantByName(
            "com.sun.star.document.MacroExecMode.NEVER_EXECUTE"
        ),
        UpdateDocMode=uno.getConstantByName("com.sun.star.document.UpdateDocMode.NO_UPDATE"),
    )
    doc = desktop.loadComponentFromURL(source.as_uri(), "_blank", 0, props)
    if doc is None or not doc.supportsService("com.sun.star." + service):
        raise ValueError
    try:
        if family == "calc":
            sheets = doc.getSheets()
            if not 0 < sheets.getCount() <= 256:
                raise ValueError
            visible = [i for i in range(sheets.getCount()) if sheets.getByIndex(i).IsVisible]
            if not visible:
                raise ValueError
            if selection == "inspect":
                names = [sheets.getByIndex(i).Name for i in visible]
                _RESULT.write_text(json.dumps(names), encoding="ascii")
                return
            fit_width = selection.startswith("width:")
            chosen = {int(n) for n in selection.removeprefix("width:").split(",")}
            if not chosen or not chosen <= set(range(len(visible))):
                raise ValueError
            selected = {visible[i] for i in chosen}
            doc.getCurrentController().setActiveSheet(sheets.getByIndex(min(selected)))
            if fit_width:
                _fit_width(doc, sheets, selected)
            _restrict_sheets(sheets, selected)
        elif selection != "all":
            raise ValueError
        options = _properties(
            ExportFormFields=False,
            ExportBookmarks=False,
            ExportNotes=False,
            ExportNotesPages=False,
            ExportHiddenSlides=False,
            ReduceImageResolution=False,
            UseLosslessCompression=True,
            IsAddStream=False,
            SinglePageSheets=False,
        )
        export = _properties(
            FilterName=family + "_pdf_Export",
            FilterData=uno.Any("[]com.sun.star.beans.PropertyValue", options),
        )
        pdf = _ROOT / "export.pdf"
        doc.storeToURL(pdf.as_uri(), export)
        shutil.copyfile(pdf, _RESULT)
    finally:
        doc.dispose()


def main(ext: str, selection: str) -> None:
    if Path(__file__) != _ROOT / "office_export.py" or {
        line.split(":")[0].strip() for line in Path("/proc/net/dev").read_text().splitlines()[2:]
    } != {"lo"}:
        raise RuntimeError
    service, family, marker = _TYPES[ext]
    source = _ROOT / ("source." + ext)
    _check_format(source, ext, marker)
    if family == "calc" and selection != "inspect":
        writable = _ROOT / ("working." + ext)
        shutil.copyfile(source, writable)
        source = writable
    _profile(os.environ["PRIVEOPDF_REGION"])
    command = (
        "/usr/lib/libreoffice/program/soffice",
        "-env:UserInstallation=" + _PROFILE.as_uri(),
        "--headless",
        "--invisible",
        "--norestore",
        "--nodefault",
        "--nologo",
        "--nofirststartwizard",
        "--accept=pipe,name=office;urp;StarOffice.ComponentContext",
    )
    with subprocess.Popen(command) as office:  # noqa: S603  # nosec B603
        try:
            _convert(_desktop(office), source, service, family, selection)
        finally:
            office.terminate()


if __name__ == "__main__":
    try:
        main(sys.argv[1], sys.argv[2])
    except (RuntimeError, ImportError):
        raise SystemExit(78) from None
    except Exception:
        raise SystemExit(65) from None
