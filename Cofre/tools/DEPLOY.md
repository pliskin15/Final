# Cofre — Guia de Deploy

## Estrutura de branches no GitHub

```
main       → código-fonte (o que você edita)
updates    → release distribuído (o que o launcher baixa)
```

O launcher aponta para a branch `updates`. Nunca coloque código
na `updates` manualmente — o `release.py` cuida disso.

---

## Primeira vez (setup do repositório)

### 1. Crie as duas branches

```bash
# No repositório local
git checkout -b main
git add .
git commit -m "chore: estrutura inicial"
git push -u origin main

# Branch updates (começa vazia, só com um placeholder)
git checkout --orphan updates
git rm -rf .
echo "# Cofre updates channel" > README.md
git add README.md
git commit -m "chore: init updates branch"
git push -u origin updates

git checkout main   # volta para main
```

### 2. Crie a pasta de release no repositório local

```
updates/
└── latest/       ← release.py grava aqui
```

```bash
mkdir -p updates/latest
echo "updates/latest/*.exe" >> .gitignore   # opcional: não commitar .exe no main
```

### 3. Configure o git para a branch updates dentro do mesmo repo

O `release.py` **não clona** — ele faz commit diretamente na
branch `updates` do repositório local. Para isso funcionar:

```bash
# Cria referência local para a branch updates (só uma vez)
git fetch origin updates
git checkout -b updates --track origin/updates
git checkout main
```

---

## Fazendo um release

### Comando completo (compila + copia + manifesto + push)

```bash
cd <raiz-do-projeto>
python tools/release.py
```

### Opções úteis

| Flag | Efeito |
|------|--------|
| `--skip-build` | Pula PyInstaller (usa `dist/Cofre.exe` existente) |
| `--skip-push`  | Gera os arquivos mas não faz push — útil para testar |

```bash
# Release rápido sem recompilar (só mudou um .py)
python tools/release.py --skip-build

# Só testa o manifesto, sem subir nada
python tools/release.py --skip-build --skip-push
```

---

## O que o release.py faz internamente

```
1. PyInstaller → dist/Cofre.exe
2. Copia Cofre.exe + todos os .py para updates/latest/
3. Calcula SHA-256 de cada arquivo → version.json
4. git checkout updates
   git add updates/latest/
   git commit -m "chore: release update"
   git push origin updates
   git checkout main    ← volta para main automaticamente
```

---

## Instalação em uma máquina nova

1. Copie `launcher.exe` para qualquer pasta no computador do usuário
2. Execute `launcher.exe`
3. O launcher baixa `Cofre.exe` + todos os `.py` + subpastas automaticamente
4. Abre o Cofre

Não é necessário instalar Python na máquina do usuário.

---

## Como o sistema de atualização funciona

```
Máquina do usuário             GitHub (branch updates)
─────────────────              ───────────────────────
launcher.exe                   updates/latest/
   │                              version.json   ← SHA-256 de cada arquivo
   │ 1. baixa version.json        Cofre.exe
   │ 2. compara SHA local ──────► core/theme.py
   │ 3. baixa só o diferente      brinks/painel.py
   │ 4. verifica SHA do .tmp      ...
   │ 5. aplica atomicamente
   └─► Cofre.exe
```

### Por que SHA-256?

O launcher **nunca** usa data/hora para decidir atualizar.
Ele compara o hash do arquivo local com o hash no manifesto.
Se forem iguais → não baixa. Isso significa:

- Atualização apenas do que realmente mudou
- Tolerante a download interrompido (o .tmp é descartado, o original fica intacto)
- Não há risco de versão parcialmente aplicada

### version.txt

Após cada atualização bem-sucedida, o launcher grava `version.txt`
com os primeiros 8 caracteres do hash do `version.json`.
O app exibe esse valor como "versão". Não é um número de versão
semântico — é uma impressão digital da release.

---

## Troubleshooting

| Sintoma | Causa provável | Solução |
|---------|----------------|---------|
| Launcher abre e fecha sem baixar | Sem conexão ou URL errada | Verifique `MANIFEST_URL` em `launcher.py` |
| "Falha de integridade" | Download corrompido | Tente novamente; se persistir, rode `release.py` de novo |
| `Cofre.exe` não encontrado após update | Primeira vez, `.exe` não estava na release anterior | Rode `release.py` com o `.exe` incluído |
| Push falha com permissão negada | Token git expirado | Atualize credenciais git (`git credential reject`) |
| `--skip-build` mas `dist/Cofre.exe` não existe | Build anterior não rodou | Rode sem `--skip-build` |

