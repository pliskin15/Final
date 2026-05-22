# Cofre — Launcher & Atualizador

## Como funciona

```
GitHub (seus .py) ──→ launcher.exe baixa tudo ──→ PyInstaller gera Cofre.exe
```

O usuário final só precisa do **CofresLauncher.exe**.  
O launcher baixa os arquivos do GitHub e gera o Cofre.exe localmente.

---

## Configuração inicial (você, desenvolvedor)

### 1. Edite as 3 linhas no topo de `launcher.py`

```python
GITHUB_USER   = "seu_usuario_github"
GITHUB_REPO   = "nome_do_repositorio"
GITHUB_BRANCH = "main"
```

### 2. Suba os arquivos do projeto no GitHub

Estrutura esperada no repositório:
```
/
├── version.json          ← controle de versão
├── menu_principal.py
├── theme.py
├── database.py
├── lojas.py
├── brinks_painel.py
├── brinks_depositos.py
├── brinks_creditos.py
├── prossegur_painel.py
├── prossegur_depositos.py
├── prossegur_creditos.py
├── Conciliacao_Cartao.py
├── Conciliacao_PixMaquineta.py
├── memorando_service.py
├── supabase_config.py
├── pixqrs.py
└── codigos_cofres.json
```

### 3. Gere o launcher.exe

Execute na sua máquina de desenvolvimento:
```
build_launcher.bat
```

O arquivo `dist\CofresLauncher.exe` é o que você distribui para as máquinas.

---

## Como atualizar o programa

1. Faça as alterações nos arquivos `.py`
2. Atualize a versão no `version.json`:
   ```json
   {
     "version": "1.1.0",
     "notas": "Descrição do que mudou",
     ...
   }
   ```
3. Suba tudo para o GitHub (`git push`)
4. Na próxima vez que o usuário abrir o launcher, ele verá a atualização disponível

---

## O que o launcher faz

| Botão | O que faz |
|---|---|
| ⬇ Baixar e Atualizar | Baixa todos os `.py` do GitHub para a pasta local |
| 🔨 Gerar .exe | Roda o PyInstaller e gera o `Cofre.exe` em `dist/` |
| ▶ Abrir pasta dist/ | Abre o Explorer na pasta com o executável gerado |

---

## Pré-requisitos na máquina onde o launcher roda

- Python 3.10+
- `pip install pyinstaller pandas openpyxl supabase python-dotenv`
- Conexão com internet (só para download)

---

## Arquivo version.json

```json
{
  "version": "1.0.0",
  "data_release": "2025-05-21",
  "notas": "Versão inicial.",
  "arquivos": ["menu_principal.py", "theme.py", "..."],
  "entrypoint": "menu_principal.py",
  "exe_name": "Cofre",
  "icone": "cofre.ico"
}
```

- **`version`** — basta mudar esse campo para o launcher detectar atualização
- **`arquivos`** — lista de todos os arquivos a baixar
- **`entrypoint`** — arquivo principal passado ao PyInstaller
- **`exe_name`** — nome do `.exe` gerado
- **`icone`** — nome do `.ico` (opcional, deixe em branco se não tiver)
