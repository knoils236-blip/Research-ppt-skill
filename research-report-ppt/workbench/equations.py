"""Shared PowerPoint equation support. The local HTTP path needs only stdlib and optional Pandoc."""
import io
import json
from pathlib import Path
import shutil
import subprocess
from xml.etree import ElementTree as ET
from xml.sax.saxutils import quoteattr
import zipfile

M = 'http://schemas.openxmlformats.org/officeDocument/2006/math'
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
A14 = 'http://schemas.microsoft.com/office/drawing/2010/main'
MC = 'http://schemas.openxmlformats.org/markup-compatibility/2006'
ET.register_namespace('m', M)
ET.register_namespace('a', A)


def _pandoc(args, data):
    return subprocess.run(['pandoc', '--sandbox', *args], input=data, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=12, check=True).stdout


def _parse_math(tex):
    # Pass a Math node, never parse user input as a Markdown document or executable TeX.
    doc = json.loads(_pandoc(['-f', 'markdown', '-t', 'json'], b''))
    doc['blocks'] = [{'t': 'Para', 'c': [{'t': 'Math', 'c': [{'t': 'DisplayMath'}, tex]}]}]
    data = _pandoc(['-f', 'json', '-t', 'pptx'], json.dumps(doc).encode())
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        slide = ET.fromstring(archive.read('ppt/slides/slide1.xml'))
    return slide.find('.//{%s}oMathPara' % M)


def native_shape(tex, pt, shape_id, x, y, w, h):
    """Return an editable p:sp, or None for the caller's image fallback. Positions are EMUs."""
    if not shutil.which('pandoc'):
        return None
    try:
        math = _parse_math(tex)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return None
    # Some readers print eqArr alignment markers as operators or red error glyphs.
    if math is None or math.find('.//{%s}eqArr' % M) is not None:
        return None
    size = round(float(pt) * 100)
    # Use an explicit upper bar. LibreOffice reads U+203E in m:acc as an acute accent.
    for acc in math.iter('{%s}acc' % M):
        symbol = acc.find('m:accPr/m:chr', {'m': M})
        if symbol is not None and symbol.get('{%s}val' % M) == '‾':
            acc.tag = '{%s}bar' % M
            acc.find('{%s}accPr' % M).tag = '{%s}barPr' % M
            symbol.tag = '{%s}pos' % M
            symbol.set('{%s}val' % M, 'top')
    # LibreOffice otherwise parses a standalone superscript star as a binary operator.
    for sup in math.iter('{%s}sup' % M):
        for run in sup.findall('{%s}r' % M):
            if run.findtext('{%s}t' % M) == '*':
                props = run.find('{%s}rPr' % M)
                if props is None:
                    props = ET.Element('{%s}rPr' % M)
                    run.insert(0, props)
                props.clear()
                ET.SubElement(props, '{%s}nor' % M)
    for run in math.iter('{%s}r' % M):
        props = ET.Element('{%s}rPr' % A, sz=str(size))
        fill = ET.SubElement(props, '{%s}solidFill' % A)
        ET.SubElement(fill, '{%s}srgbClr' % A, val='101B30')
        ET.SubElement(props, '{%s}latin' % A, typeface='Cambria Math')
        run.insert(1 if run.find('{%s}rPr' % M) is not None else 0, props)
    xml = ET.tostring(math, encoding='unicode')
    return f'''<p:sp xmlns:p="{P}" xmlns:a="{A}" xmlns:a14="{A14}">
      <p:nvSpPr><p:cNvPr id="{int(shape_id)}" name="Equation {int(shape_id)}" descr={quoteattr(tex)}/>
      <p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>
      <p:spPr><a:xfrm><a:off x="{int(x)}" y="{int(y)}"/><a:ext cx="{int(w)}" cy="{int(h)}"/></a:xfrm>
      <a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln><a:noFill/></a:ln></p:spPr>
      <p:txBody><a:bodyPr anchor="ctr" wrap="none" lIns="0" tIns="0" rIns="0" bIns="0"><a:noAutofit/></a:bodyPr>
      <a:lstStyle/><a:p><a:pPr algn="ctr"><a:buNone/><a:defRPr sz="{size}"/></a:pPr>
      <a14:m>{xml}</a14:m><a:endParaRPr sz="{size}"/></a:p></p:txBody></p:sp>'''


def render(tex):
    """Use the workbench's bundled MathJax renderer in Node, without npm installation."""
    if not shutil.which('node'):
        raise RuntimeError('直接渲染公式需要 Node.js，或改用自带 MathJax 的本地工作台')
    js = Path(__file__).with_name('lib') / 'mathjax-tex-svg.js'
    code = """require(process.argv[1]);try{
      process.stdout.write(JSON.stringify(renderEquation(require('fs').readFileSync(0,'utf8'))))
    }catch(e){console.error(e.message);process.exitCode=1}"""
    proc = subprocess.run(['node', '-e', code, str(js.resolve())], input=tex.encode(),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=12)
    if proc.returncode:
        raise ValueError(proc.stderr.decode().strip())
    return json.loads(proc.stdout)


def add_equation(slide, tex, x, y, w, h, pt=24, native=True):
    """Insert into a python-pptx slide. Box in inches. Return 'omml' or 'png'."""
    from lxml import etree
    import pymupdf
    from pptx.util import Inches

    result = render(tex)
    tex = result['tex']
    width, height = [result[key] * pt / 72 for key in ('width', 'height')]
    if width > w or height > h:
        raise ValueError(f'公式需要 {width:.2f} × {height:.2f} 英寸，请增加空间或拆分长式')
    with pymupdf.open(stream=result['svg'].encode(), filetype='svg') as doc:
        page = doc[0]
        scale = 384 * width / page.rect.width
        png = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=True).tobytes('png')
    pic = slide.shapes.add_picture(io.BytesIO(png), Inches(x+(w-width)/2), Inches(y+(h-height)/2),
                                   Inches(width), Inches(height))
    pic._element.nvPicPr.cNvPr.set('descr', tex)
    shape = native_shape(tex, pt, pic.shape_id, pic.left, pic.top, pic.width, pic.height) if native else None
    if not shape:
        return 'png'
    alt = etree.fromstring(f'<mc:AlternateContent xmlns:mc="{MC}"><mc:Choice xmlns:a14="{A14}" Requires="a14">{shape}</mc:Choice><mc:Fallback/></mc:AlternateContent>')
    pic._element.addprevious(alt)
    alt[1].append(pic._element)
    return 'omml'
