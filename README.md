# PDF to EPUB Converter (Smart & Optimized)

Uma ferramenta avançada para converter livros técnicos e literários de PDF para EPUB, otimizada para leitura em **Kindle** e **Calibre**. Foca em limpeza de texto, recuperação de metadados e formatação de código.

## 🚀 Funcionalidades

- **Busca Automática de Metadados**: Detecta título/autor pelo nome do arquivo e baixa automaticamente:
  - Capa em alta resolução (Google Books).
  - ISBN, Editora, Data de Publicação e Sinopse.
  - Avaliações e Tags (Assuntos).
- **Limpeza Inteligente**:
  - Remove cabeçalhos e rodapés repetitivos usando análise estatística.
  - Reconstrói parágrafos quebrados e hifenização.
  - Detecta capítulos automaticamente (nomes ou "Abertura").
- **Otimização para Kindle**:
  - Texto forçado em **Justify** (mesmo em dispositivos teimosos).
  - Margens zeradas para maximizar a área de leitura.
  - Blocos de código (`pre`) com destaque visual (fundo cinza, borda, fonte monoespaçada) para livros técnicos.
- **Compatibilidade Calibre**:
  - Identificadores `isbn` e `google_id` injetados corretamente para integração com plugins do Calibre.
- **Controle de Qualidade (QA)**:
  - Integração com `epubcheck` para validar a estrutura final.

## 📦 Instalação

Este projeto utiliza **uv** para gerenciamento de dependências (mas funciona com pip padrão).

### Pré-requisitos

- Python 3.10+
- Java (apenas para rodar o validador `epubcheck` opcional)

### Configuração

1.  Clone o repositório:

    ```bash
    git clone https://github.com/seu-usuario/ConvertPdf2Pub.git
    cd ConvertPdf2Pub
    ```

2.  Instale as dependências:

    ```bash
    # Com uv (Recomendado)
    uv sync

    # Com pip
    pip install -r pyproject.toml # (ou gere requirements.txt)
    ```

## 🛠️ Como Usar

O modo principal é interativo, facilitando o processamento em lote.

1.  Coloque seus arquivos PDF na pasta `pdf/`.
2.  Execute o script principal:

    ```bash
    uv run python main.py
    ```

3.  No menu interativo:
    - Selecione o número do livro que deseja converter.
    - O script irá analisar o layout, baixar metadados e gerar o EPUB na pasta `epub/`.
    - Se o arquivo já existir, você pode optar por criar novamente ou apenas rodar o QA.

### Estrutura de Pastas

- `pdf/`: Coloque seus arquivos de entrada aqui.
- `epub/`: Arquivos convertidos aparecerão aqui.
- `src/`: Código fonte (extrator, analisador, metadados).

## ⚙️ Detalhes Técnicos

- **Identificação**: Usa nome do arquivo "Título - Autor.pdf" para buscar na API do Google Books.
- **Formatação**: CSS injetado em cada capítulo para garantir a consistência visual.
- **Tratamento de Erros**: O script de metadados faz patch manual no arquivo OPF para garantir que o Calibre leia os IDs corretamente, mesmo em arquivos EPUB 3.0.
