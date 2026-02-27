<!--
SYNC IMPACT REPORT
==================
Version change: N/A → 1.0.0 (initial ratification)
Modified principles: N/A (initial creation)
Added sections:
  - Core Principles (6 principles)
  - Scalability & Architecture
  - Development Workflow
  - Governance
Removed sections: N/A
Templates requiring updates:
  - .specify/templates/plan-template.md: ✅ no changes needed (generic template)
  - .specify/templates/spec-template.md: ✅ no changes needed (generic template)
  - .specify/templates/tasks-template.md: ✅ no changes needed (generic template)
Follow-up TODOs: None
-->

# Whiplash MVP Constitution

## Core Principles

### I. Reproducibility-First

All analysis pipelines MUST be fully reproducible from raw data to final figures.

- Environment dependencies MUST be pinned via `pyproject.toml` with exact versions
- Configuration (embedding parameters, event windows, region definitions) MUST be stored
  in YAML/JSON files under `config/`, never hardcoded in notebooks or scripts
- Every notebook MUST have a clear narrative structure: question → method → figures → conclusion
- Random seeds MUST be set and documented where stochastic methods are used
- Data provenance MUST be tracked: raw downloads preserved, processing steps versioned

**Rationale**: Scientific credibility requires that any reviewer can reproduce results from
the same inputs. This principle ensures the MVP can withstand peer review scrutiny and
enables future collaborators to build on the work.

### II. Scalability by Design

All code MUST be structured to scale from MVP (5 regional time series) to full
Sub-Saharan Africa analysis (~25K-150K pixels).

- Data I/O MUST use xarray with lazy loading (dask-ready) for all NetCDF operations
- Analysis functions MUST operate on 1D time series and be mappable over spatial dimensions
  via `xarray.apply_ufunc` or simple loops
- Outputs MUST be saved as NetCDF with proper CF-compliant metadata and coordinates
- Memory-intensive operations MUST be designed for chunked processing
- No pixel-level loops in Python; vectorized operations or compiled extensions only

**Rationale**: The MVP demonstrates feasibility; the science requires continental-scale
application. Writing scalable code from the start prevents costly rewrites and ensures
the MVP directly supports dissertation-level analysis.

### III. Separation of Concerns

Code MUST be organized into distinct modules with clear responsibilities.

- `src/` contains reusable Python modules; `notebooks/` contains exploration and figures
- Each module in `src/` MUST have a single, well-defined purpose:
  - `data_utils.py`: Data acquisition, aggregation, masking
  - `edm_core.py`: Embedding, S-map, Jacobian extraction
  - `velocity.py`: Velocity field computation, anomaly metrics
  - `conventional.py`: SPI/SPEI benchmark computation
  - `viz.py`: Publication-quality figure generation
  - `regions.py`: Region definition and spatial utilities
- Notebooks MUST import from `src/` modules; complex logic MUST NOT live in notebooks
- Configuration files in `config/` MUST NOT contain code, only data

**Rationale**: Clear separation enables independent testing, easier debugging, and allows
different team members (or future collaborators) to work on different components without
conflicts.

### IV. Publication-Quality Output

All figures MUST meet publication standards for peer-reviewed journals and conference
presentations.

- Figures MUST use explicit matplotlib styling (no default styles)
- All figures MUST be saved in both PNG (300 dpi) and PDF (vector) formats
- Figure functions MUST accept configurable output paths and format options
- Axis labels, legends, and colorbars MUST have proper units and readable fonts
- Spatial plots MUST use appropriate projections via cartopy with proper coastlines
  and borders

**Rationale**: The MVP's success is measured by figures that convince a PhD committee and
anchor conference presentations. Publication-quality output from the start eliminates
costly figure rework later.

### V. Validation Against Ground Truth

All novel metrics MUST be validated against known compound events and compared to
established indices.

- The event catalog (`config/events.yaml`) MUST include documented drought-to-flood
  events with literature references
- Velocity anomaly metrics MUST be compared side-by-side with SPI-1/SPI-3 and
  SPEI-1/SPEI-3 for the same regions and periods
- Validation MUST include both positive cases (metric activates for known events) and
  negative cases (metric remains quiet during normal seasonal transitions)
- Quantitative skill metrics (e.g., detection rates, false positive rates) MUST be
  computed where ground truth permits

**Rationale**: A novel detection method is only useful if it demonstrably outperforms or
complements existing approaches. Rigorous validation against known events and established
benchmarks is essential for scientific acceptance.

### VI. Incremental Development

Development MUST proceed through well-defined phases with clear checkpoints.

- Notebook sequence (01-06) defines the development pipeline:
  1. Data acquisition → 2. Event catalog → 3. Embedding calibration →
  4. Velocity anomaly → 5. Benchmark comparison → 6. Synthesis figures
- Each notebook MUST be independently runnable given its input dependencies
- Intermediate outputs MUST be saved to `data/processed/` for checkpoint recovery
- Each phase MUST produce verifiable artifacts before proceeding to the next
- Breaking changes to earlier phases MUST trigger re-execution of dependent notebooks

**Rationale**: Scientific analysis is iterative. Clear phase boundaries with saved
intermediates enable rapid iteration, facilitate debugging, and allow parallel work
on independent components.

## Scalability & Architecture

### Technical Stack

- **Language**: Python 3.11+
- **Primary Dependencies**: xarray, dask, numpy, scipy, scikit-learn, matplotlib,
  cartopy, pyEDM, climate-indices
- **Data Formats**: NetCDF (CF-compliant) for all gridded data, YAML for configuration
- **Environment Management**: pyproject.toml with pinned dependencies

### Data Architecture

- **Raw Data**: GLDAS-2.1 daily root-zone soil moisture (gitignored, documented
  acquisition scripts)
- **Processed Data**: Dekadal (10-day) aggregates, regional extracts in NetCDF
- **External Data**: SPI/SPEI reference indices, agricultural impact data

### Spatial Strategy

- **MVP Scope**: Regional spatial averages (~2°×2° boxes) for 3-5 documented events
- **Scale Target**: 0.25° GLDAS (~25K pixels) or 0.1° FLDAS (~150K pixels) for
  full Sub-Saharan Africa
- **Chunking Strategy**: Spatial chunks for parallel processing; temporal chunks
  avoided to preserve time series integrity

## Development Workflow

### Version Control

- All notebooks MUST be version-controlled with cleared outputs (use nbstripout or
  similar)
- Meaningful commits after each completed notebook or module update
- Branch-based development for experimental features

### Testing Approach

- Module functions in `src/` SHOULD have unit tests for core algorithms
- Notebooks serve as integration tests with documented expected outputs
- Validation notebooks (05, 06) serve as acceptance tests against known events

### Documentation

- README.md MUST include setup instructions, data acquisition steps, and execution order
- Each notebook MUST begin with a markdown cell stating its purpose and dependencies
- Configuration files MUST include comments explaining each parameter

## Governance

### Constitution Authority

This constitution defines non-negotiable standards for the Whiplash MVP project. All
code contributions, notebook additions, and architectural decisions MUST comply with
these principles.

### Amendment Process

1. Proposed amendments MUST be documented with rationale
2. Amendments affecting core principles (I-VI) require explicit justification
3. Version increments follow semantic versioning:
   - MAJOR: Principle removal or fundamental redefinition
   - MINOR: New principle or significant guidance expansion
   - PATCH: Clarifications and non-semantic refinements
4. All amendments MUST update `LAST_AMENDED_DATE`

### Compliance Review

- Code reviews MUST verify adherence to Scalability by Design (Principle II)
- Figure outputs MUST be reviewed against Publication-Quality Output (Principle IV)
- New analysis methods MUST demonstrate Validation Against Ground Truth (Principle V)

### Guidance Reference

For runtime development guidance specific to implementation details, refer to
`docs/development.md` (when created) or the specification documents in `specs/`.

**Version**: 1.0.0 | **Ratified**: 2026-02-26 | **Last Amended**: 2026-02-26
