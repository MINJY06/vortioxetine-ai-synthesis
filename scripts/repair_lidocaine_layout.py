"""Repair images and layout without rewriting Solar-authored report prose."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from rdkit import Chem
from rdkit.Chem import rdDepictor
from rdkit.Chem.Draw import rdMolDraw2D
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, Cm

FONT = Path('C:/Windows/Fonts/malgun.ttf')
GLYPHS = TTFont(str(FONT)).getBestCmap()
BLUE = '#2456a6'
ORANGE = '#b86200'
TEAL = '#007f76'
LIDO = 'CCN(CC)CC(=O)Nc1c(C)cccc1C'
AMINE = 'CCNCC'
PRECURSOR = 'Cc1cccc(C)c1NC(=O)CCl'
AMMONIUM = 'CC[NH+](CC)CC(=O)Nc1c(C)cccc1C'


def text(draw, xy, value, size=34, fill='#202b38', anchor=None):
    value = value.replace('⁺', '(+)').replace('⁻', '(-)').replace('−', '-')
    missing = [c for c in value if not c.isspace() and ord(c) not in GLYPHS]
    if missing:
        raise ValueError('Unsupported diagram glyphs: ' + repr(missing))
    draw.text(xy, value, font=ImageFont.truetype(str(FONT), size), fill=fill, anchor=anchor)


def canvas(height, title):
    image = Image.new('RGB', (1800, height), 'white')
    text(ImageDraw.Draw(image), (40, 16), title, 40)
    return image


def molecule(image, smiles, box, atoms=(), bonds=(), color=(0.65, 0.85, 0.95)):
    x, y, width, height = box
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError('Invalid chemical structure')
    rdDepictor.Compute2DCoords(mol)
    drawer = rdMolDraw2D.MolDraw2DCairo(width, height)
    drawer.drawOptions().padding = 0.12
    drawer.drawOptions().bondLineWidth = 3
    drawer.drawOptions().fixedFontSize = 32
    drawer.DrawMolecule(mol, highlightAtoms=list(atoms), highlightBonds=list(bonds), highlightAtomColors={a: color for a in atoms}, highlightBondColors={b: color for b in bonds})
    coords = [(x + drawer.GetDrawCoords(i).x, y + drawer.GetDrawCoords(i).y) for i in range(mol.GetNumAtoms())]
    drawer.FinishDrawing()
    image.paste(Image.open(io.BytesIO(drawer.GetDrawingText())).convert('RGB'), (x, y))
    return mol, coords


def arrow(draw, points, color, width=6):
    draw.line(points, fill=color, width=width)
    end, prev = points[-1], points[-3]
    angle = math.atan2(end[1]-prev[1], end[0]-prev[0])
    length = 23
    wings = [(end[0]-length*math.cos(angle+a), end[1]-length*math.sin(angle+a)) for a in (-0.45, 0.45)]
    draw.polygon([end, *wings], fill=color)


def curve(draw, start, control1, control2, end, color):
    pts = []
    for i in range(101):
        t = i/100
        pts.append(tuple((1-t)**3*start[j]+3*(1-t)**2*t*control1[j]+3*(1-t)*t*t*control2[j]+t**3*end[j] for j in (0, 1)))
    arrow(draw, pts, color)


def generate_images(folder):
    folder.mkdir(parents=True)
    pm = Chem.MolFromSmiles(PRECURSOR)
    carbon, chlorine = pm.GetSubstructMatch(Chem.MolFromSmarts('[CH2][Cl]'))
    cut = pm.GetBondBetweenAtoms(carbon, chlorine).GetIdx()
    lm = Chem.MolFromSmiles(LIDO)
    nitrogen = next(a.GetIdx() for a in lm.GetAtoms() if a.GetSymbol()=='N' and a.GetDegree()==3)
    bridge = next(a.GetIdx() for a in lm.GetAtomWithIdx(nitrogen).GetNeighbors() if any(n.GetSymbol()=='C' and any(b.GetBondType()==Chem.BondType.DOUBLE and b.GetOtherAtom(n).GetSymbol()=='O' for b in n.GetBonds()) for n in a.GetNeighbors()))
    formed = lm.GetBondBetweenAtoms(nitrogen, bridge).GetIdx()
    definitions = [('fig_lidocaine.png', LIDO, '리도카인 유리염기', (), ()), ('fig_diethylamine.png', AMINE, '디에틸아민: 2차 아민 / N의 비공유 전자쌍', (2,), ()), ('fig_chloroacetyl_xyridide.png', PRECURSOR, 'Chloroacetyl xylidide: C–Cl 반응 중심', (carbon, chlorine), (cut,))]
    for filename, smiles, title, atoms, bonds in definitions:
        image = canvas(470, title)
        molecule(image, smiles, (120, 70, 1560, 380), atoms, bonds)
        image.save(folder/filename)
    image = canvas(520, 'S01 · 반응 전후 구조 — 실제 모델 예측 경로')
    molecule(image, AMINE, (0, 100, 420, 290), (2,))
    molecule(image, PRECURSOR, (460, 100, 540, 290), (carbon, chlorine), (cut,), (1, .80, .55))
    molecule(image, LIDO, (1190, 100, 610, 290), (nitrogen, bridge), (formed,), (.55, .88, .80))
    d = ImageDraw.Draw(image)
    for x, label in [(40, '디에틸아민'), (490, 'Chloroacetyl xylidide'), (1260, '리도카인')]: text(d, (x, 70), label, 30)
    text(d, (425, 230), '+', 45)
    arrow(d, [(1010, 250), (1080, 250), (1175, 250)], '#202b38')
    text(d, (1010, 165), '에탄올', 30)
    text(d, (1000, 205), 'Parrot top-1', 24)
    text(d, (35, 410), '생성 C–N: 청록     절단 C–Cl: 주황     기존 아마이드 유지', 33)
    text(d, (35, 463), '온도·시간 미제공 / 시약·부산물 생략 순반응식 — 완전 수지식 아님', 29)
    image.save(folder/'fig_reaction_overview.png')
    image = canvas(1000, 'S01 · 전자쌍 이동 — 가능한 SN2 해석(계산 결과 아님)')
    _, nc = molecule(image, AMINE, (20, 110, 650, 300), (2,))
    _, pc = molecule(image, PRECURSOR, (950, 110, 820, 300), (carbon, chlorine), (cut,), (1, .80, .55))
    d = ImageDraw.Draw(image)
    text(d, (50, 78), 'Nu: 중성 2차 아민', 32, BLUE)
    text(d, (1000, 78), 'E: Cl이 붙은 메틸렌 탄소', 32, ORANGE)
    n, c, cl = nc[2], pc[carbon], pc[chlorine]
    start = (n[0], n[1]-32)
    for dx in (-6, 6): d.ellipse((start[0]+dx-3, start[1]-3, start[0]+dx+3, start[1]+3), fill=BLUE)
    curve(d, start, (start[0], 65), (c[0]-50, 65), (c[0]-4, c[1]-12), BLUE)
    middle = ((c[0]+cl[0])/2, (c[1]+cl[1])/2)
    curve(d, middle, (middle[0], middle[1]-100), (cl[0]+40, cl[1]-100), (cl[0]+10, cl[1]-15), ORANGE)
    text(d, (460, 445), '① N 비공유 전자쌍 → C', 34, BLUE)
    text(d, (1030, 445), '② C–Cl 결합 전자쌍 → Cl', 34, ORANGE)
    molecule(image, AMMONIUM+'.[Cl-]', (0, 600, 830, 310), (nitrogen,))
    molecule(image, LIDO, (1010, 600, 790, 310))
    d = ImageDraw.Draw(image)
    text(d, (40, 548), '치환 직후: N–H 유지 / N⁺ + Cl⁻', 32)
    text(d, (1130, 548), '탈양성자화 후: 중성 3차 아민', 30)
    arrow(d, [(840, 750), (900, 750), (1000, 750)], TEAL)
    text(d, (830, 690), '염기 B', 28, TEAL)
    text(d, (1010, 910), '+ BH⁺ + Cl⁻ (산 포획 종)', 29)
    text(d, (40, 955), 'B는 양성자 수용체의 일반 표기. 추가 시약의 종류·양은 모델이 확정하지 않음.', 28)
    image.save(folder/'fig_electron_flow.png')
    image = canvas(550, 'S01 · 반응 부위와 작용기')
    molecule(image, AMINE, (0, 90, 560, 300), (2,))
    molecule(image, PRECURSOR, (700, 90, 1070, 300), (carbon, chlorine), (cut,), (1, .80, .55))
    d=ImageDraw.Draw(image)
    text(d, (50, 410), 'Nu: 2차 아민 N', 34, BLUE)
    text(d, (700, 410), 'E: C–Cl의 C / 기존 아마이드 유지', 34, ORANGE)
    text(d, (50, 475), '부분전하 δ+와 형식전하 +는 다름. 극성 표시는 정성적 해석이며 양자 계산값이 아님.', 28)
    image.save(folder/'fig_functional_groups.png')
    image = canvas(620, 'S01 · 형식전하 확인')
    molecule(image, AMINE, (0, 90, 500, 280), (2,))
    molecule(image, AMMONIUM+'.[Cl-]', (580, 90, 1150, 280), (nitrogen,))
    d=ImageDraw.Draw(image)
    text(d, (30, 395), '반응 전 N: 결합 3개 + 비공유 전자쌍 1개 → 0', 32)
    text(d, (30, 450), '치환 직후 N: 결합 4개 → +1 / Cl⁻: −1 / 전하 합: 0', 32)
    text(d, (30, 505), '탈양성자화 후: 리도카인 0 + BH⁺(+1) + Cl⁻(−1) → 합 0', 32)
    text(d, (30, 565), '전하 보존은 필요 조건이며, 반응 가능성·속도·수율을 증명하지 않음.', 29)
    image.save(folder/'fig_formal_charge.png')


def all_text(doc):
    return [node.text for node in doc.element.xpath('.//w:t')]


def font(run, size):
    run.font.name = 'Malgun Gothic'
    run.font.size = Pt(size)
    fonts = run._element.get_or_add_rPr().rFonts
    fonts.set(qn('w:eastAsia'), '맑은 고딕')


def repair(source, output):
    if output.exists(): raise FileExistsError(output)
    output.mkdir(parents=True)
    images = output/'images'
    generate_images(images)
    doc = Document(source)
    before = all_text(doc)
    original_map = {hashlib.sha256(p.read_bytes()).hexdigest(): p.name for p in (source.parent/'images').glob('*.png')}
    count = 0
    for shape in doc.inline_shapes:
        relation = shape._inline.graphic.graphicData.pic.blipFill.blip.embed
        part = doc.part.related_parts[relation]
        name = original_map.get(hashlib.sha256(part.blob).hexdigest())
        if name is None: raise ValueError('Embedded image has no matching original file')
        part._blob = (images/name).read_bytes()
        with Image.open(images/name) as im: ratio = im.height/im.width
        width = 6.3 if name not in ('fig_lidocaine.png','fig_diethylamine.png','fig_chloroacetyl_xyridide.png') else 5.3
        shape.width = Inches(width)
        shape.height = Inches(width*ratio)
        count += 1
    for section in doc.sections:
        section.page_width, section.page_height = Cm(21), Cm(29.7)
        section.top_margin = section.bottom_margin = Cm(1.65)
        section.left_margin = section.right_margin = Cm(1.8)
        section.header_distance = section.footer_distance = Cm(.8)
    for name in ['Normal', 'Body Text', 'List Paragraph', 'Caption']:
        style = doc.styles[name]
        style.font.name = 'Malgun Gothic'
        style.font.size = Pt(10)
        style.paragraph_format.line_spacing = 1.12
        style.paragraph_format.space_after = Pt(4)
        style.paragraph_format.space_before = Pt(0)
    for paragraph in doc.paragraphs:
        pf = paragraph.paragraph_format
        pf.line_spacing = 1.12
        pf.space_before = Pt(0)
        pf.space_after = Pt(4)
        pf.keep_with_next = False
        pf.keep_together = False
        pf.widow_control = True
        pf.page_break_before = False
        heading = paragraph.style.name.startswith('Heading')
        if heading:
            pf.keep_with_next = True
            pf.space_before = Pt(10)
            size = 13 if paragraph.style.name == 'Heading 1' else 11
        else: size = 10
        if paragraph._p.xpath('.//w:drawing'):
            pf.keep_with_next = True
            pf.space_after = Pt(2)
        for run in paragraph.runs: font(run, size)
        # Empty spacer paragraphs are removed; explicit cover page breaks remain.
        if not paragraph.text.strip() and not paragraph._p.xpath('.//w:drawing | .//w:br | .//w:sectPr | .//w:fldChar'):
            paragraph._p.getparent().remove(paragraph._p)
    for table in doc.tables:
        table.autofit = False
        widths = [6.8/len(table.columns)]*len(table.columns)
        for i,col in enumerate(table.columns): col.width=Inches(widths[i])
        for row_index, row in enumerate(table.rows):
            for element in list(row._tr.xpath('./w:trPr/w:trHeight')): element.getparent().remove(element)
            for i,cell in enumerate(row.cells):
                cell.width=Inches(widths[min(i,len(widths)-1)])
                for paragraph in cell.paragraphs:
                    pf=paragraph.paragraph_format
                    pf.line_spacing=1.0
                    pf.space_before=Pt(0)
                    pf.space_after=Pt(2)
                    pf.keep_with_next=False
                    pf.keep_together=False
                    for run in paragraph.runs: font(run,9)
            if row_index==0:
                pr=row._tr.get_or_add_trPr()
                if not pr.findall(qn('w:tblHeader')): pr.append(OxmlElement('w:tblHeader'))
    if before != all_text(doc): raise AssertionError('Solar-authored prose changed')
    target=output/(source.stem+'_서식수정.docx')
    doc.save(target)
    reread=Document(target)
    assert all_text(reread)==before and len(reread.inline_shapes)==count==7
    notes={'source':str(source),'output':str(target),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'prose_preserved':True,'images_replaced':count,'font':str(FONT),'page_count_verified':False,'content_warnings':['원문에 디에틸아민을 3차 아민으로 부르는 오류가 있음. 실제로는 2차 아민이며 새 그림은 이를 올바르게 표시함.','원문의 SN2(베이트먼-하트윅) 명칭은 부정확함. SN2와 Buchwald–Hartwig 반응을 혼동하면 안 됨.','CN(C)c1ccncc1은 DMAP(4-dimethylaminopyridine)이며 원문의 N-methylimidazole 분류는 잘못됨.','원문 문장과 표는 Solar 작성 원문을 보존했으므로 제출 전 수정 스킬에 따라 Solar 재생성이 필요함.']}
    (output/'repair_manifest.json').write_text(json.dumps(notes,ensure_ascii=False,indent=2),encoding='utf-8')
    print(str(target))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args()
    repair(args.source,args.output_dir)
