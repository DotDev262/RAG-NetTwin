# RAG-NetTwin: Retrieval-Augmented Generation for Network Configuration Validation

A research system that synthesizes network CLI configurations from natural language intents using GraphRAG, multi-vendor knowledge graphs, and three-tier validation to minimize LLM hallucinations.

**Evaluated on**: Cisco IOS-XE 17.6, Juniper JunOS, FRRouting v10.6.1 ($N = 75$ intents)

---

## Key Results ($N = 75$)

| Metric | Vanilla LLM | RAG-NetTwin |
|--------|-------------|-------------|
| Strict Semantic Validation (SV) | 94.67% (`71/75`) | **92.00%** (`69/75`) |
| Hallucination Rate (HR) | 25.33% (`19/75`) | **10.67%** (`8/75`) |
| Hallucination-Free Rate | 74.67% (`56/75`) | **89.33%** (`67/75`) |
| Parameter Extraction Accuracy (PEA / CFR) | 97.33% (`73/75`) | **97.33%** (`73/75`) |
| GNS3 Command Acceptance Rate (CAR) | 0.00% | **90.54%** (`88.74%` exec $N=63$) |
| GNS3 Interoperability Success Rate (ISR) | N/A | **78.57%** (`11/14`) |
| Functional Success Score (FSC) | 0.00% (`0/75`) | **64.00%** (`48/75` PASS) |

---

## Key Features

- **GraphRAG**: Hierarchical knowledge graph (1,686 nodes, 162 Leiden communities, $k \ge 15$ God-node pruning)
- **Mandatory Citation Refinement**: Every generated command includes a verifiable documentation citation
- **Version-Locked Retrieval**: Filters by OS version (IOS-XE 17.6, JunOS, FRRouting v10.6.1)
- **State-Invariant Graph Controller (SIGC)**: Topology graph registry (`config/alignment_rules_registry.json`) with synthesis-time constraint injection and interactive conflict interception
- **Multi-Tier Validation Pipeline**:
  - **Tier 1**: Batfish static analysis (syntax validation)
  - **Tier 1.5**: Topology-Aware Validation (OSPF adjacency, BGP session, MTU, subnet continuity, ACL direction)
  - **Tier 2**: Referential Integrity (parameter-command consistency)
- **Compile-Time LLM Rule Encoder**: Automated offline extraction of cross-vendor alignment rules from RFCs and command references (`src.rule_encoder`)
- **Multi-Vendor**: Cisco IOS-XE, Juniper JunOS, FRRouting (FRR)
- **API Key Rotation**: Automatic rotation across multiple Groq API keys on rate limit

---

## Detailed Documentation

- **[v2 Complete User Guide](docs/USAGE_V2.md)**: State-Invariant Graph Controller, Topology-Aware Validation, and Offline Rule Encoder CLI.
- **[Usage Guide](docs/USAGE.md)**: Interactive CLI and evaluation workflows.
- **[Installation Guide](docs/INSTALLATION.md)**: Setup and Batfish WSL instructions.

---

## Quick Start

```bash
git clone https://github.com/your-repo/RAG-NetTwin.git
cd RAG-NetTwin

python -m venv .venv && source .venv/bin/activate
uv sync
```

**Requirements:** Python 3.10+, Groq API key, Docker (for Batfish/GNS3)

### Running the Interactive CLI

Launch the main pipeline interface:

```bash
uv run python main.py
```

The interactive CLI guides you through:
1. **Natural Language Intent Parsing**: Extracts target protocols, actions, and parameters into a `StructuredIntent`.
2. **Knowledge-Grounded Generation**: Synthesizes CLI commands with **direct command-to-chunk provenance** linking each command block back to authoritative documentation chunk IDs.
3. **Multi-Tier Validation**: Pre-validates syntax using Batfish (Tier 1) and referential checks with auto-refinement.
4. **Digital Twin Topology Export**:
   - **Standard Network Environment**: Exports to a pre-defined multi-tier core/distribution lab (`results/standard_environment.gns3`).
   - **Dynamic Intent Topology**: Generates custom linear topologies tailored specifically to the input intent (`results/topology.gns3`).
5. **Grounding Audit Trail**: Automatically writes a full markdown audit report (`results/audits/`) and offers interactive CLI chunk inspection with syntax highlighting and vendor page references.
6. **Closed-Loop GNS3 Emulation**: Validates commands on hardware/emulated consoles in either a persistent **Standard Network Environment** (reusing existing nodes without project deletion) or a fresh dynamic lab.

---

## Running Evaluation

```bash
# Paper evaluation (35 intents, three-tier validation)
uv run python run_paper_eval.py --run-gns3

# Strict Verification Mode (short-circuits GNS3 on Batfish failure)
uv run python run_paper_eval.py --run-gns3

# Observational Mode (pushes unvalidated configs to study hardware impact)
uv run python run_paper_eval.py --run-gns3 --evaluation-mode observational

# Retrieval benchmark
uv run python benchmarks/graph_retrieval_benchmark.py

# Unit tests
uv run pytest
```

---

## Project Structure

```
RAG-NetTwin/
├── benchmarks/           # Performance comparison scripts
├── paper-analysis/       # Results analysis, figures, statistics
│   ├── generate_paper_figures.py
│   ├── statistical_analysis.py   # Bootstrap CIs, Wilcoxon, 5-fold CV
│   ├── hyperparameter_ablation.py
│   └── figures/          # Generated paper figures (300 DPI JPG)
├── src/
│   ├── rag/              # GraphRAG config generation, vector store
│   ├── validation/       # Batfish/GNS3 validators
│   └── evaluation/       # Hallucination detection
├── data/
│   ├── graph_corpus/     # Cisco/Juniper CLI documentation corpus
│   ├── graph_db/         # Knowledge graph (JSON, chunk mappings)
│   └── chroma_db/        # Vector embeddings
└── run_paper_eval.py     # Main evaluation engine
```

---

## Statistical Rigor

- **Bootstrap CIs**: 95% confidence intervals (N=1000 resamples)
- **Wilcoxon signed-rank**: p<0.001 for all metrics vs baseline
- **Cohen's d**: 1.22 (SV), 3.11 (CAR), 4.12 (HR-Free)
- **5-fold cross-validation**: Reported as mean ± std
- **Hyperparameter ablation**: Community budget=15, cosine threshold=0.70

---

## License

MIT License — See LICENSE file
