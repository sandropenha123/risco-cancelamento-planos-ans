"""Monta o artigo no modelo Word da disciplina (estilos SBC do arquivo do professor).

Uso: python gerar_artigo.py <modelo.docx> <saida.docx>
"""
import os
import re
import shutil
import struct
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conteudo as C  # noqa: E402

LANG = '<w:lang w:val="pt-BR"/>'
EMU_CM = 360000


def runs(texto, extra=''):
    """Converte **negrito** e *itálico* em runs."""
    saida = []
    for parte in re.split(r'(\*\*[^*]+\*\*|\*[^*]+\*)', texto):
        if not parte:
            continue
        rpr = extra
        if parte.startswith('**'):
            parte, rpr = parte[2:-2], rpr + '<w:b/>'
        elif parte.startswith('*'):
            parte, rpr = parte[1:-1], rpr + '<w:i/>'
        saida.append(f'<w:r><w:rPr>{rpr}{LANG}</w:rPr><w:t xml:space="preserve">{escape(parte)}</w:t></w:r>')
    return ''.join(saida)


def par(estilo, texto, ppr_extra='', tab=False, rpr=''):
    t = f'<w:r><w:rPr>{LANG}</w:rPr><w:tab/></w:r>' if tab else ''
    return (f'<w:p><w:pPr><w:pStyle w:val="{estilo}"/>{ppr_extra}<w:rPr>{LANG}</w:rPr></w:pPr>'
            f'{t}{runs(texto, rpr)}</w:p>')


def titulo(nivel, texto):
    return par('Heading1' if nivel == 1 else 'Heading2', texto, '<w:ind w:hanging="0" w:start="0"/>')


def tamanho_png(caminho):
    with open(caminho, 'rb') as f:
        f.read(16)
        return struct.unpack('>II', f.read(8))


class Montador:
    def __init__(self):
        self.imagens = []  # (rId, nome, origem)
        self.fig_id = 10

    def figura(self, caminho, largura_cm):
        w, h = tamanho_png(caminho)
        cx = int(largura_cm * EMU_CM)
        cy = int(cx * h / w)
        rid = f'rIdArt{len(self.imagens) + 1}'
        nome = f'artigo_fig{len(self.imagens) + 1}.png'
        self.imagens.append((rid, nome, caminho))
        self.fig_id += 1
        i = self.fig_id
        return (f'<w:p><w:pPr><w:pStyle w:val="Figure"/><w:keepNext/><w:spacing w:before="200" w:after="0"/>'
                f'<w:rPr>{LANG}</w:rPr></w:pPr><w:r><w:rPr>{LANG}</w:rPr><w:drawing>'
                f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
                f'<wp:effectExtent l="0" t="0" r="0" b="0"/><wp:docPr id="{i}" name="Figura{i}"/>'
                '<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
                '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                f'<pic:nvPicPr><pic:cNvPr id="{i}" name="Figura{i}"/><pic:cNvPicPr><a:picLocks noChangeAspect="1"/></pic:cNvPicPr></pic:nvPicPr>'
                f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
                f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
                '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
                '</wp:inline></w:drawing></w:r></w:p>')


def tabela(t):
    """t: legenda, larguras (dxa), linhas; opcionais: fonte (meios pontos, padrão 19) e espaco (dxa, padrão 30)."""
    larg = t['larguras']
    fonte = t.get('fonte', 19)
    esp = t.get('espaco', 30)
    borda = ''.join(f'<w:{lado} w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
                    for lado in ('top', 'start', 'bottom', 'end'))
    linhas = []
    ultima = len(t['linhas']) - 1
    for i, linha in enumerate(t['linhas']):
        cels = []
        # todas as linhas ficam juntas; a última não se prende ao parágrafo seguinte
        manter = '' if i == ultima else '<w:keepNext/>'
        for j, (txt, w) in enumerate(zip(linha, larg)):
            jc = 'start' if j == 0 else 'center'
            rpr = '<w:b/>' if i == 0 else ''
            cels.append(
                f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/><w:tcBorders>{borda}</w:tcBorders>'
                '<w:vAlign w:val="center"/></w:tcPr>'
                f'<w:p><w:pPr><w:pStyle w:val="Normal"/>{manter}<w:spacing w:before="{esp}" w:after="{esp}" '
                f'w:line="240" w:lineRule="auto"/><w:jc w:val="{jc}"/><w:rPr>{LANG}</w:rPr></w:pPr>'
                f'{runs(txt, rpr + f"<w:sz w:val=\"{fonte}\"/><w:szCs w:val=\"{fonte}\"/>")}</w:p></w:tc>')
        cabec = '<w:trPr><w:tblHeader/><w:cantSplit/></w:trPr>' if i == 0 else '<w:trPr><w:cantSplit/></w:trPr>'
        linhas.append(f'<w:tr>{cabec}{"".join(cels)}</w:tr>')
    if t.get('grupos'):
        # linha extra de cabeçalho com células mescladas: [(rótulo, número de colunas), ...]
        cels, j = [], 0
        for rotulo, n in t['grupos']:
            w = sum(larg[j:j + n])
            j += n
            cels.append(
                f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/><w:gridSpan w:val="{n}"/><w:tcBorders>{borda}'
                '</w:tcBorders><w:vAlign w:val="center"/></w:tcPr>'
                f'<w:p><w:pPr><w:pStyle w:val="Normal"/><w:keepNext/><w:spacing w:before="{esp}" w:after="{esp}" '
                f'w:line="240" w:lineRule="auto"/><w:jc w:val="center"/><w:rPr>{LANG}</w:rPr></w:pPr>'
                f'{runs(rotulo, f"<w:b/><w:sz w:val=\"{fonte}\"/><w:szCs w:val=\"{fonte}\"/>")}</w:p></w:tc>')
        linhas.insert(0, f'<w:tr><w:trPr><w:tblHeader/><w:cantSplit/></w:trPr>{"".join(cels)}</w:tr>')
    grade = ''.join(f'<w:gridCol w:w="{w}"/>' for w in larg)
    leg = par('Caption', t['legenda'], '<w:keepNext/><w:spacing w:before="200" w:after="120"/>')
    tbl = (f'<w:tbl><w:tblPr><w:tblW w:w="{sum(larg)}" w:type="dxa"/><w:jc w:val="center"/>'
           '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:start w:w="80" w:type="dxa"/>'
           f'<w:end w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>{grade}</w:tblGrid>'
           f'{"".join(linhas)}</w:tbl>')
    return leg + tbl + par('Normal', '', '<w:spacing w:before="0" w:after="0"/>')


def corpo(m, sect_titulo):
    x = [
        par('Ttulo', C.TITULO, '<w:spacing w:before="240" w:after="0"/>'),
        (f'<w:p><w:pPr><w:pStyle w:val="Author"/><w:rPr>{LANG}</w:rPr></w:pPr>{runs(C.AUTOR)}'
         f'<w:r><w:rPr><w:vertAlign w:val="superscript"/>{LANG}</w:rPr><w:t>1</w:t></w:r></w:p>'),
        ('<w:p><w:pPr><w:pStyle w:val="Normal"/><w:spacing w:before="240" w:after="0"/><w:jc w:val="center"/>'
         f'<w:rPr>{LANG}</w:rPr></w:pPr><w:r><w:rPr><w:rStyle w:val="AddressChar"/><w:vertAlign w:val="superscript"/>'
         '</w:rPr><w:t>1</w:t></w:r><w:r><w:rPr><w:rStyle w:val="AddressChar"/></w:rPr>'
         '<w:t>Especialização em Ciência de Dados</w:t><w:br/>'
         '<w:t>Universidade Tecnológica Federal do Paraná (UTFPR)</w:t></w:r></w:p>'),
        par('Email', C.EMAIL),
        sect_titulo,
        (f'<w:p><w:pPr><w:pStyle w:val="Abstract"/><w:rPr></w:rPr></w:pPr><w:r><w:rPr><w:b/></w:rPr>'
         f'<w:t>Abstract.</w:t></w:r><w:r><w:rPr><w:lang w:val="en-US"/></w:rPr>'
         f'<w:t xml:space="preserve"> {escape(C.ABSTRACT)}</w:t></w:r></w:p>'),
        (f'<w:p><w:pPr><w:pStyle w:val="Abstract"/><w:rPr></w:rPr></w:pPr><w:r><w:rPr><w:b/></w:rPr>'
         f'<w:t>Resumo.</w:t></w:r><w:r><w:rPr>{LANG}</w:rPr>'
         f'<w:t xml:space="preserve"> {escape(C.RESUMO)}</w:t></w:r></w:p>'),
    ]
    primeiro = True
    for bloco in C.CORPO:
        tipo = bloco[0]
        if tipo == 'h1':
            x.append(titulo(1, bloco[1])); primeiro = True
        elif tipo == 'h2':
            x.append(titulo(2, bloco[1])); primeiro = True
        elif tipo == 'p':
            x.append(par('Normal', bloco[1], tab=not primeiro)); primeiro = False
        elif tipo == 'tab':
            x.append(tabela(bloco[1])); primeiro = True
        elif tipo == 'fig':
            _, caminho, larg, leg = bloco
            x.append(m.figura(caminho, larg))
            x.append(par('Caption', leg, '<w:spacing w:before="120" w:after="200"/>'))
            primeiro = True
        elif tipo == 'eq':
            # equação numerada: texto centralizado e o número à direita
            _, texto, n = bloco
            x.append(par('Normal', f'{texto}  ({n})', '<w:spacing w:before="60" w:after="60"/>'
                         '<w:jc w:val="center"/>'))
            primeiro = True
        elif tipo == 'bullet':
            x.append(par('Normal', bloco[1], '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="2"/></w:numPr>'
                         '<w:jc w:val="start"/>'))
        elif tipo == 'ref':
            # impede quebra de linha junto ao travessão das páginas (ex.: 1346–1364)
            texto = re.sub(r'(\d)–(\d)', '\\1\u2060–\u2060\\2', bloco[1])
            x.append(par('Reference', texto, '<w:jc w:val="start"/>'))
    return ''.join(x)


def main(modelo, saida):
    tmp = tempfile.mkdtemp()
    with zipfile.ZipFile(modelo) as z:
        z.extractall(tmp)
    doc_path = os.path.join(tmp, 'word', 'document.xml')
    doc = open(doc_path, encoding='utf-8').read()
    ini = doc.index('<w:body>') + len('<w:body>')
    sect_final = re.findall(r'<w:sectPr>(?:(?!<w:sectPr>).)*?</w:sectPr>\s*</w:body>', doc, flags=re.S)[-1]
    sect_titulo = re.search(r'<w:p><w:pPr><w:sectPr>.*?</w:sectPr></w:pPr></w:p>', doc, flags=re.S).group(0)
    m = Montador()
    novo = doc[:ini] + corpo(m, sect_titulo) + sect_final + '</w:document>'
    open(doc_path, 'w', encoding='utf-8').write(novo)

    # imagens: remove a do modelo e adiciona as do artigo
    rels_path = os.path.join(tmp, 'word', '_rels', 'document.xml.rels')
    rels = open(rels_path, encoding='utf-8').read()
    rels = re.sub(r'<Relationship Id="rId3"[^>]*/>', '', rels)
    os.remove(os.path.join(tmp, 'word', 'media', 'image1.png'))
    novas = ''.join(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                    f'relationships/image" Target="media/{nome}"/>' for rid, nome, _ in m.imagens)
    open(rels_path, 'w', encoding='utf-8').write(rels.replace('</Relationships>', novas + '</Relationships>'))
    for _, nome, origem in m.imagens:
        shutil.copy(origem, os.path.join(tmp, 'word', 'media', nome))

    # metadados
    agora = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    core_path = os.path.join(tmp, 'docProps', 'core.xml')
    core = open(core_path, encoding='utf-8').read()
    core = re.sub(r'<dc:creator>.*?</dc:creator>', f'<dc:creator>{C.AUTOR}</dc:creator>', core)
    core = re.sub(r'<cp:lastModifiedBy>.*?</cp:lastModifiedBy>', f'<cp:lastModifiedBy>{C.AUTOR}</cp:lastModifiedBy>', core)
    core = re.sub(r'<dc:title>.*?</dc:title>', f'<dc:title>{escape(C.TITULO)}</dc:title>', core)
    core = re.sub(r'<dcterms:created [^>]*>.*?</dcterms:created>',
                  f'<dcterms:created xsi:type="dcterms:W3CDTF">{agora}</dcterms:created>', core)
    core = re.sub(r'<dcterms:modified [^>]*>.*?</dcterms:modified>',
                  f'<dcterms:modified xsi:type="dcterms:W3CDTF">{agora}</dcterms:modified>', core)
    core = re.sub(r'<cp:lastPrinted>.*?</cp:lastPrinted>', '', core)
    core = re.sub(r'<cp:revision>.*?</cp:revision>', '<cp:revision>1</cp:revision>', core)
    open(core_path, 'w', encoding='utf-8').write(core)
    app_path = os.path.join(tmp, 'docProps', 'app.xml')
    app = open(app_path, encoding='utf-8').read()
    app = re.sub(r'<TotalTime>.*?</TotalTime>', '', app)
    open(app_path, 'w', encoding='utf-8').write(app)

    if os.path.exists(saida):
        os.remove(saida)
    with zipfile.ZipFile(saida, 'w', zipfile.ZIP_DEFLATED) as z:
        for raiz, _, arquivos in os.walk(tmp):
            for a in arquivos:
                cam = os.path.join(raiz, a)
                z.write(cam, os.path.relpath(cam, tmp).replace(os.sep, '/'))
    shutil.rmtree(tmp)
    print('gerado:', saida, '| figuras:', len(m.imagens))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
