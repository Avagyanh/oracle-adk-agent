# Oracle MCP Server - Project Structure

Generated: November 13, 2025

## Directory Tree

```
oracle-mcp-server/
├── .bumpversion.cfg
├── .env
├── .gitignore
├── .github/
│   └── workflows/
│       ├── bump-version-number.yaml
│       ├── linter.yaml
│       ├── run-evals.yaml
│       └── unittests.yaml
├── CONTRIB.md
├── Dockerfile
├── LICENSE
├── README.md
├── evals/
│   ├── promptfooconfig.yaml
│   └── python_provider.py
├── list_tools.py
├── oracle_agent_instructions.md
├── PROJECT_STRUCTURE.md
├── pyproject.toml
├── rdkit_mcp/
│   ├── __init__.py
│   ├── base_tools.py
│   ├── db_ops.py
│   ├── decorators.py
│   ├── inspect_schema.py
│   ├── oracle_prompts.py
│   ├── register_tools.py
│   ├── settings.py
│   ├── types.py
│   ├── utils.py
│   ├── Chem/
│   │   ├── __init__.py
│   │   ├── Descriptors.py
│   │   ├── Draw.py
│   │   ├── rdDepictor.py
│   │   ├── rdMMPA.py
│   │   ├── rdMolDescriptors.py
│   │   ├── rdchem/
│   │   │   ├── __init__.py
│   │   │   └── Mol.py
│   │   └── Scaffolds/
│   │       ├── __init__.py
│   │       └── MurckoScaffold.py
│   └── DataStructs/
│       ├── __init__.py
│       └── TanimotoSimilarity.py
├── rdkit_mcp_clients/
│   └── openai.py
├── results/
│   ├── ... (csv files)
│   └── inspect_schema.log
├── run_client.py
├── run_server.py
├── settings.example.yaml
├── settings.yaml
├── tests/
│   └── test_list_tools.py
└── uv.lock
```

## File Summary

### Root Files
- `.bumpversion.cfg` - Version bumping configuration
- `.env` - Environment variables
- `.gitignore` - Git ignore rules
- `CONTRIB.md` - Contribution guidelines
- `Dockerfile` - Docker container configuration
- `LICENSE` - Project license
- `README.md` - Project documentation
- `list_tools.py` - Tool listing utility
- `oracle_agent_instructions.md` - Instructions for the Oracle agent
- `PROJECT_STRUCTURE.md` - Project structure documentation
- `pyproject.toml` - Project configuration and dependencies
- `run_client.py` - Client runner script
- `run_server.py` - Server runner script
- `settings.example.yaml` - Example settings file
- `settings.yaml` - Active settings file
- `uv.lock` - Dependency lock file

### GitHub Workflows
- `.github/workflows/bump-version-number.yaml` - Version bumping workflow
- `.github/workflows/linter.yaml` - Linting workflow
- `.github/workflows/run-evals.yaml` - Evaluation workflow
- `.github/workflows/unittests.yaml` - Unit testing workflow

### Evaluation Tools
- `evals/promptfooconfig.yaml` - Prompt evaluation configuration
- `evals/python_provider.py` - Python provider for evaluations

### Core Module (rdkit_mcp/)
- `__init__.py` - Package initialization
- `base_tools.py` - Base tool implementations
- `db_ops.py` - Database operations
- `decorators.py` - Decorators for tools
- `inspect_schema.py` - Schema inspection tools
- `oracle_prompts.py` - Oracle specific prompts
- `register_tools.py` - Tool registration
- `settings.py` - Settings configuration
- `types.py` - Type definitions
- `utils.py` - Utility functions

### Chemistry Module (rdkit_mcp/Chem/)
- `__init__.py` - Package initialization
- `Descriptors.py` - Molecular descriptors
- `Draw.py` - Drawing utilities
- `rdDepictor.py` - 2D depiction
- `rdMMPA.py` - Matched molecular pair analysis
- `rdMolDescriptors.py` - Molecular descriptors
- **rdchem/** - Core chemistry submodule
  - `__init__.py`
  - `Mol.py` - Molecule operations
- **Scaffolds/** - Scaffold analysis submodule
  - `__init__.py`
  - `MurckoScaffold.py` - Murcko scaffold operations

### Data Structures Module (rdkit_mcp/DataStructs/)
- `__init__.py` - Package initialization
- `TanimotoSimilarity.py` - Tanimoto similarity calculations

### Clients Module (rdkit_mcp_clients/)
- `openai.py` - OpenAI client implementation

### Results Directory (results/)
- `inspect_schema.log` - Log file for schema inspection
- `*.csv` - CSV files containing query results

### Tests
- `tests/test_list_tools.py` - Tests for tool listing

## Project Statistics
- **Total Files**: ~45 unique files
- **Python Files**: ~33 Python modules
- **Configuration Files**: YAML, TOML
- **Documentation**: README, CONTRIB, PROJECT_STRUCTURE, oracle_agent_instructions
- **CI/CD**: 4 GitHub Actions workflows

## Main Components

### 1. **RDKit MCP Server** (rdkit_mcp/)
Core module providing tools for molecular chemistry operations using RDKit library.

### 2. **Chemistry Operations** (rdkit_mcp/Chem/)
RDKit chemistry wrapper tools:
- Molecular descriptors calculation
- 2D/3D molecular depiction
- Matched molecular pair analysis
- Scaffold analysis

### 3. **Data Structure Operations** (rdkit_mcp/DataStructs/)
Similarity metrics and data structure operations.

### 4. **Client Implementations** (rdkit_mcp_clients/)
Integration with external services (OpenAI).

### 5. **Server/Client Infrastructure**
- `run_server.py` - Start the MCP server
- `run_client.py` - Start the client
- Tools management and registration

### 6. **Evaluation & Testing**
- Unit tests in `tests/`
- Evaluation suite in `evals/` with prompt evaluation
