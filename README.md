# CentralTV M3U – Playlist gratuita para SS IPTV

Gera automaticamente uma lista **M3U** com todos os canais de TV aberta disponíveis em [CentralTV](https://redecentraltv.com.br/), otimizada para **SS IPTV**, IPTV Smarters, TiviMate, VLC e similares.

Atualiza a cada **6 horas**. Canais inativos só são removidos após **6 atualizações consecutivas** com falha. Novos canais são adicionados automaticamente.

---

## 📺 Como usar

### Link direto da playlist (raw)

Depois de publicar o repositório no GitHub, use:

```
https://raw.githubusercontent.com/SEU-USUARIO/centraltv-m3u/main/playlist.m3u
```

No **SS IPTV**:
1. Abra o app → **Lista de canais** → **+** → **Adicionar lista**
2. Cole o link acima
3. Aguarde o carregamento

### Categorias (group-title)

Os canais vêm agrupados exatamente como no site:

| Categoria              | Exemplos                  |
|------------------------|---------------------------|
| Nacional               | SBT, MBC Brasil…          |
| Regional               | TV3 Curitiba, CNT…        |
| Notícias e Jornalismo  | TV Câmara, Canal UOL…     |
| Cultura e Educação     | TV Cultura, TV Escola…    |
| Entretenimento         | …                         |
| Esportes               | …                         |
| Religiosos             | …                         |
| Agronegócio            | …                         |

---

## ⚙️ Funcionamento

1. **Scraper** consulta a API pública do CentralTV (`/rest/v1/ctv_channels`)
2. **Checker** testa cada stream HLS (m3u8) para ver se responde
3. **State Manager** mantém histórico em `data/state.json`:
   - Canal online → `fail_count = 0`
   - Canal offline / sumiu → `fail_count += 1`
   - `fail_count >= 6` → remove da lista
   - Canal novo → adiciona
4. **M3U Generator** grava `playlist.m3u` com tags otimizadas para SS IPTV:
   - `tvg-id`, `tvg-name`, `tvg-logo`, `group-title`

---

## 🚀 Instalação local

```bash
git clone https://github.com/SEU-USUARIO/centraltv-m3u.git
cd centraltv-m3u
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python src/main.py
```

Opções úteis:

```bash
python src/main.py --help
python src/main.py --skip-check          # mais rápido (não testa streams)
python src/main.py -v                    # log detalhado
python src/main.py -o minha_lista.m3u
```

---

## 🤖 Atualização automática (GitHub Actions)

O workflow `.github/workflows/update.yml` roda:

- A cada **6 horas** (cron)
- Manualmente (botão “Run workflow”)
- Quando você altera o código

Ele gera a playlist, faz commit e push de volta para o repositório.  
O arquivo `playlist.m3u` fica sempre atualizado no branch `main`.

> **Importante**: após criar o repositório, habilite as Actions e conceda permissão de escrita (`Settings → Actions → General → Workflow permissions → Read and write`).

---

## 📁 Estrutura do projeto

```
centraltv-m3u/
├── src/
│   ├── main.py            # ponto de entrada
│   ├── scraper.py         # busca canais na API
│   ├── checker.py         # valida se o stream toca
│   ├── state_manager.py   # persistência + regra dos 6 fails
│   └── m3u_generator.py   # gera o arquivo .m3u
├── data/
│   └── state.json         # estado persistente (gerado)
├── playlist.m3u           # lista final (gerada)
├── .github/workflows/
│   └── update.yml         # atualização automática
├── requirements.txt
└── README.md
```

---

## ⚠️ Avisos

- Os streams pertencem às emissoras / ao CentralTV. Este projeto apenas agrega links públicos.
- Streams podem ficar offline temporariamente; a regra de 6 falhas evita remoção prematura.
- Use apenas para fins pessoais / educacionais.
- Respeite os termos de uso do site de origem.

---

## 📜 Licença

MIT – use, modifique e redistribua livremente.
