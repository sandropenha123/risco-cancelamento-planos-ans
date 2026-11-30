"""Cópia local e completa da base PDA 024 da ANS (divulgação de 05/11/2026). Substitui as coletas por pergunta.

Guarda, fora do repositório, em E:/dados_ans/2026-11-05:
  originais/AAAAMM/*.zip      como a ANS publicou, nada é apagado
  parquet/AAAAMM/UF.parquet   as mesmas linhas, com todas as colunas
  controle/AAAAMM/*.json      tamanho, SHA-256, Last-Modified, linhas e somas de cada arquivo
  apoio/                      cadastro das operadoras, dicionário e páginas de listagem
  manifesto.csv               tudo acima, por arquivo

Um download por vez; a conversão roda em paralelo. É retomável: o que está pronto é pulado.
Para se aparecer um arquivo mais novo que a divulgação congelada, para não misturar safras.
Uso: python -I src/baixar_base.py [--meses 202609 ...]
"""
import argparse
import csv
import glob
import hashlib
import json
import os
import re
import sys
import time
import urllib.request
import zipfile
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as pacsv
import pyarrow.parquet as pq

PDA = 'https://dadosabertos.ans.gov.br/FTP/PDA/'
BASE = PDA + 'informacoes_consolidadas_de_beneficiarios-024/'
RAIZ = 'E:/dados_ans/2026-11-05'
LIMITE = datetime(2026, 11, 7, tzinfo=timezone.utc)  # 05/11 com folga de fuso
CONVERSORES, FILA = 4, 8


class SafraNova(Exception):
    pass


def insistir(funcao, tentativas=6):
    for i in range(tentativas):
        try:
            return funcao()
        except (OSError, EOFError) as e:
            if i == tentativas - 1:
                raise
            print(f'  nova tentativa em {10 * (i + 1)} s ({e})', flush=True)
            time.sleep(10 * (i + 1))


def gravar_json(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho + '.parcial', 'w', encoding='utf-8') as f:
        json.dump(dados, f, indent=1, ensure_ascii=False)
    os.replace(caminho + '.parcial', caminho)


def baixar(url, destino, congelado=True):
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    resumo, recebido = hashlib.sha256(), 0
    with urllib.request.urlopen(url, timeout=90) as r:
        modificado = r.headers.get('Last-Modified')
        if congelado and modificado and parsedate_to_datetime(modificado) >= LIMITE:
            raise SafraNova(f'{url} é de {modificado}')
        esperado = int(r.headers.get('Content-Length') or 0)
        with open(destino + '.parcial', 'wb') as f:
            while bloco := r.read(1 << 20):
                f.write(bloco)
                resumo.update(bloco)
                recebido += len(bloco)
    if esperado and recebido != esperado:
        raise EOFError(f'download incompleto: {recebido} de {esperado}')
    os.replace(destino + '.parcial', destino)
    return {'url': url, 'bytes': recebido, 'sha256': resumo.hexdigest(), 'last_modified': modificado,
            'baixado_em': datetime.now(timezone.utc).isoformat(timespec='seconds')}


def converter(original, destino, controle):
    with zipfile.ZipFile(original) as z:  # a leitura completa confere o CRC
        membros = z.namelist()
        if len(membros) != 1:
            raise ValueError(f'{original}: {membros}')
        bruto = z.read(membros[0])
    colunas = bruto[:bruto.index(b'\n')].decode('utf-8-sig', 'replace').replace('"', '').strip().split(';')
    tipos = {c: pa.int64() if c.startswith('QT_') else pa.string() for c in colunas}
    for codificacao in ('utf8', 'latin-1'):
        try:
            t = pacsv.read_csv(pa.BufferReader(bruto),
                               read_options=pacsv.ReadOptions(encoding=codificacao, block_size=1 << 25),
                               parse_options=pacsv.ParseOptions(delimiter=';'),
                               convert_options=pacsv.ConvertOptions(column_types=tipos))
            break
        except pa.ArrowInvalid:
            if codificacao == 'latin-1':
                raise
    esperadas = bruto.count(b'\n') - (1 if bruto.endswith(b'\n') else 0)
    if t.num_rows != esperadas:
        raise ValueError(f'{original}: {t.num_rows} linhas lidas, {esperadas} no arquivo')
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    pq.write_table(t, destino + '.parcial', compression='zstd')
    os.replace(destino + '.parcial', destino)
    with open(controle, encoding='utf-8') as f:
        info = json.load(f)
    info.update(linhas=t.num_rows, colunas=len(colunas), codificacao=codificacao,
                bytes_parquet=os.path.getsize(destino),
                **{f'soma_{c.lower()}': pc.sum(t[c]).as_py() or 0 for c in colunas if c.startswith('QT_')})
    gravar_json(controle, info)


def texto(url):
    with urllib.request.urlopen(url, timeout=90) as r:
        return r.read().decode('utf-8', 'replace')


def baixar_apoio():
    for pasta in ('informacoes_consolidadas_de_beneficiarios-024', 'operadoras_de_plano_de_saude_ativas',
                  'operadoras_de_plano_de_saude_canceladas'):
        html = insistir(lambda: texto(f'{PDA}{pasta}/'))
        for nome in sorted(set(re.findall(r'href="([^"/?]+\.(?:csv|ods|pdf))"', html, re.I))):
            destino = f'{RAIZ}/apoio/{pasta}/{nome}'
            if not os.path.exists(destino):
                gravar_json(f'{RAIZ}/apoio/{pasta}/{nome}.json',
                            insistir(lambda: baixar(f'{PDA}{pasta}/{nome}', destino, congelado=False)))


def manifesto():
    linhas = []
    for c in sorted(glob.glob(f'{RAIZ}/controle/*/*.json')):
        with open(c, encoding='utf-8') as f:
            linhas.append({'arquivo': os.path.basename(c)[:-5], **json.load(f)})
    campos = list(dict.fromkeys(k for r in linhas for k in r))
    with open(f'{RAIZ}/manifesto.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, campos)
        w.writeheader()
        w.writerows(linhas)
    return linhas


def main():
    sys.stdout.reconfigure(encoding='utf-8', line_buffering=True)
    ap = argparse.ArgumentParser()
    ap.add_argument('--meses', nargs='*')
    op = ap.parse_args()
    baixar_apoio()
    meses = op.meses or sorted(set(re.findall(r'href="(\d{6})/"', insistir(lambda: texto(BASE)))), reverse=True)
    falhas, pendentes, inicio = [], {}, time.time()

    def colher(maximo):
        while len(pendentes) > maximo:
            prontos, _ = wait(list(pendentes), return_when=FIRST_COMPLETED)
            for p in prontos:
                nome = pendentes.pop(p)
                if p.exception():
                    falhas.append(nome)
                    print(f'{nome} ERRO na conversão {p.exception()!r}', flush=True)

    with ProcessPoolExecutor(CONVERSORES) as pool:
        try:
            for k, mes in enumerate(meses, 1):
                html = insistir(lambda: texto(f'{BASE}{mes}/'))
                os.makedirs(f'{RAIZ}/apoio/paginas', exist_ok=True)
                pagina = f'{RAIZ}/apoio/paginas/{mes}.html'
                if not os.path.exists(pagina):
                    with open(pagina, 'w', encoding='utf-8') as f:
                        f.write(html)
                nomes = sorted(set(re.findall(r'href="([^"/]+\.zip)"', html, re.I)))
                if len(nomes) < 27:
                    falhas.append(mes)
                    print(f'{mes} ERRO só {len(nomes)} arquivos', flush=True)
                    continue
                total = 0
                for nome in nomes:
                    original = f'{RAIZ}/originais/{mes}/{nome}'
                    controle = f'{RAIZ}/controle/{mes}/{nome}.json'
                    uf = re.search(r'-([A-Z]{2})-\d{4}_\d\d\.zip$', nome).group(1)
                    destino = f'{RAIZ}/parquet/{mes}/{uf}.parquet'
                    try:
                        if not (os.path.exists(original) and os.path.exists(controle)):
                            gravar_json(controle, insistir(lambda: baixar(f'{BASE}{mes}/{nome}', original)))
                        with open(controle, encoding='utf-8') as f:
                            info = json.load(f)
                        total += info['bytes']
                        if 'linhas' not in info or not os.path.exists(destino):
                            colher(FILA - 1)
                            pendentes[pool.submit(converter, original, destino, controle)] = nome
                    except SafraNova:
                        raise
                    except Exception as e:
                        falhas.append(nome)
                        print(f'{nome} ERRO {e!r}', flush=True)
                print(f'{mes} baixado ({k}/{len(meses)}), {total / 2**20:.0f} MiB, {time.time() - inicio:.0f} s desde o início',
                      flush=True)
        except SafraNova as e:
            falhas.append('safra nova')
            print(f'PAROU: a ANS republicou a base ({e})', flush=True)
        colher(0)
    linhas = manifesto()
    print(f'fim: {len(linhas)} arquivos, {sum("linhas" in r for r in linhas)} convertidos, falhas: {falhas}')
    if falhas:
        sys.exit(1)


if __name__ == '__main__':
    main()
