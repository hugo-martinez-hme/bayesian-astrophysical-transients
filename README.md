# Bayesian Astrophysical Transients

A scientific software project for **probabilistic diagnosis and active observation planning under incomplete astronomical evidence**. A discrete Bayesian network models relationships between source classes, latent physical properties, dust extinction and instrumental observations. Exact inference estimates class probabilities and ranks additional measurements by their expected information gain.

Developed jointly by **Anxo Grandal Lama and Hugo Martínez Estévez** for the *Reasoning with Uncertainty (RAIN)* course, BSc in Artificial Intelligence, Universidade de Vigo, Spain. This is an academic research prototype, not an operational astronomical alert broker.

## Overview

- A 12-node, 18-edge directed acyclic graph (DAG) with 12 conditional probability tables (CPTs) specified as domain-informed design assumptions.
- Exact Bayesian inference using variable elimination (`pgmpy`), including queries over latent physical variables.
- Partial-evidence diagnosis: unobserved variables are marginalized, not imputed as negative detections.
- Active observation ranking by expected reduction in class entropy.
- Multi-catalogue data integration, configurable discretization, strict input validation, and reproducible evaluation on frozen synthetic and real datasets.
- A console interface, a Streamlit dashboard, and automated mathematical and experimental regression tests.

## Interactive dashboard

The Streamlit dashboard provides an observatory-inspired workspace for probabilistic diagnosis, exploration of causal dependencies and active observation planning.

![RAIN Observatory dashboard](docs/figures/dashboard_home.png)

### Diagnosis and observation planning

Explore posterior class probabilities, inspect latent physical properties and rank missing observations by their expected information gain.

![Diagnostic workspace](docs/figures/dashboard_diagnosis.png)

### Bayesian network explorer

Inspect the network structure, distinguish observed and unobserved variables, explore node dependencies and examine conditional probability distributions.

![Bayesian network explorer](docs/figures/dashboard_network.png)

Run the dashboard locally:

```bash
PYTHONPATH=. python -m streamlit run src/view/dashboard.py
```

## Probabilistic model

The target variable, `Tipo_Transitorio`, has four states: `SN_Ia` (Type Ia supernova), `SN_II` (Type II supernova), `AGN` (active galactic nucleus), and `Variable_Estelar` (variable star).

| Role | Variables (original implementation names) |
| --- | --- |
| Galactic context | `Galaxia_Anfitriona`, `Ubicacion_Galactica` |
| Target | `Tipo_Transitorio` |
| Latent physics and environment | `Temperatura_Intrinseca`, `Luminosidad_Pico`, `Velocidad_Expansion`, `Extincion_Polvo` |
| Instrumental observations | `Color_Observado`, `Magnitud_Aparente`, `Emision_RayosX`, `Anchura_Lineas`, `Forma_Curva_Luz` |

The two context variables and five instrumental observables constitute the seven possible evidence inputs. The joint distribution factorizes according to the DAG; its CPTs are documented in Appendix A of the [original architecture specification](docs/Entrega_Arquitectura_transitorios_astrofisicos.pdf) (Spanish).

### Explaining away

Dust extinction can redden a source and reduce its apparent brightness. The model captures this ambiguity with two photometric colliders:

```mermaid
graph TD
    T[Intrinsic temperature] --> C[Observed colour]
    D[Dust extinction] --> C
    D --> M[Apparent magnitude]
    L[Peak luminosity] --> M
```

This is a subgraph, not the complete network. With photometry fixed, conditioning on severe rather than low extinction can increase the posterior probability of high intrinsic temperature or luminosity. This is conditional sensitivity within the specified model, not an individual causal counterfactual or empirical proof of the causal graph.

### Active observation planning

For target class $T$, current evidence $e$, and an unobserved variable $X$, the expected information gain is

$$
IG(X \mid e) = H(T \mid e) - \sum_x P(X=x \mid e)\,H(T \mid e,X=x).
$$

Entropy uses base-two logarithms, so the gain is measured in bits. The planner ranks the missing observables by this quantity (`ganancia_info_ig` in `DiagnosisResult`). It is equivalent to conditional mutual information for fixed evidence. It estimates utility under the model, not the actual benefit of acquiring a telescope observation.

## Datasets and reproducibility

| Dataset | Objects | Mean observed variables (out of 7) |
| --- | ---: | ---: |
| Synthetic, frozen `validation_set.csv` | 300 | 5.89 |
| Real, frozen `real_ztf_catalog.csv` | 185 | 2.93 |

The synthetic benchmark uses class-dependent generation rules, instrumental noise and partial evidence (75 objects per class). The real dataset is a convenience sample assembled from multiple astronomical catalogues using extraction seed 42 and a target of 50 objects per class.

| Reference class | Real objects | Source |
| --- | ---: | --- |
| Type Ia supernova | 50 | ZTF BTS + ALeRCE |
| Type II supernova | 50 | ZTF BTS + ALeRCE |
| Variable star | 50 | ALeRCE/ZTF + IRSA dust |
| AGN | 35 | XMM-Newton + SDSS DR18 |

The [extraction metadata](data/real_ztf_catalog_metadata.json) records provenance and completeness. The [ETL script](scripts/fetch_real_catalog.py) integrates [ZTF Bright Transient Survey](https://sites.astro.caltech.edu/ztf/bts/), [ALeRCE](https://alerce.science/), [ESA XMM-Newton Science Archive](https://nxsa.esac.esa.int/), [SDSS DR18 SkyServer](https://skyserver.sdss.org/dr18/) and NASA/IPAC IRSA Galactic Dust. Repeating the evaluation does not require querying these services or regenerating the frozen catalogues.

`RealDataLoader` validates present measurements and supports configurable physical thresholds (`config.json`) or percentile-derived thresholds. Real-catalogue evaluation explicitly enables `allow_missing_sensors=True`: missing values are omitted from evidence, while corrupt values are rejected. The batch evaluator rejects invalid records and duplicate object identifiers rather than silently changing the evaluation population.

## Experimental results

The following results were reproduced with the original `pgmpy` inference engine on the frozen datasets. The calibration analysis uses unrounded maximum posterior probabilities and ten equal-width bins; it does not fit or recalibrate the model.

| Metric | Synthetic | Real |
| --- | ---: | ---: |
| Correct predictions | 233/300 | 110/185 |
| Accuracy | 77.67% | 59.46% |
| Macro F1 | 0.7830 | 0.5263 |
| Multiclass Brier score | 0.3552 | 0.5175 |
| Mean confidence | 81.90% | 75.45% |
| Mean confidence minus accuracy | +4.23 pp | +16.00 pp |
| Top-label ECE (10 bins) | 0.0674 | 0.2576 |

The Brier score is the mean summed squared error across the four class probabilities (uniform prediction baseline: 0.75). Top-label ECE is the sample-weighted absolute difference between mean confidence and empirical accuracy in occupied bins. Neither metric alone establishes full multiclass calibration.

### Error and calibration analysis

In the real sample, **48 of 50 variable stars were classified as AGN**. For these errors, the model ranked galactic location or X-ray emission as the most informative missing observation. Whether acquiring those measurements would improve classification remains untested.

The real sample also exhibits substantial overconfidence: in the 60–70% confidence bin, **none of 37 predictions is correct**, despite a mean confidence of 66.30%. This is a sample-specific failure mode, not a population-wide estimate. Small bin counts and the class-dependent sampling process limit interpretation of ECE.

| Synthetic benchmark | Real catalogue |
| --- | --- |
| ![Synthetic confusion matrix](docs/figures/confusion_matrix_normalized.png) | ![Real confusion matrix](docs/figures/confusion_matrix_normalized_real.png) |
| ![Synthetic reliability diagram](docs/figures/calibration_reliability.png) | ![Real reliability diagram](docs/figures/calibration_reliability_real.png) |
| [Classification metrics](reports/evaluation_metrics.json) · [Calibration metrics](reports/calibration_metrics.json) | [Classification metrics](reports/evaluation_metrics_real.json) · [Calibration metrics](reports/calibration_metrics_real.json) |

### Dust and conditional sensitivity

| Mean posterior class entropy (bits) | Low | Moderate | Severe |
| --- | ---: | ---: | ---: |
| Synthetic | 0.60 | 0.64 | 0.76 |
| Real | 0.96 | 1.00 | 1.30 |

The severe-extinction group has higher mean entropy in both samples. Separately, the synthetic conditional sensitivity audit of red or faint objects finds mean posterior shifts of +0.4572 for high intrinsic temperature, +0.4029 for very high peak luminosity and +0.0787 for Type Ia supernovae when conditioning on severe rather than low dust extinction. These are changes under model conditioning, not intervention effects.

See the [synthetic dust analysis](docs/figures/explaining_away_dust_analysis.png) and [real dust analysis](docs/figures/explaining_away_dust_analysis_real.png).

## Installation and usage

Reference environment: Python 3.14.10 on Arch Linux (WSL). Other versions have not been verified. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

Run either interface:

```bash
# Console
PYTHONPATH=. python main.py

# Web dashboard
PYTHONPATH=. python -m streamlit run src/view/dashboard.py
```

Reproduce the frozen benchmarks (without `--regenerate`):

```bash
PYTHONPATH=. python scripts/evaluate_batch.py
PYTHONPATH=. python scripts/evaluate_batch.py --real
```

JSON reports are written to `reports/` and figures to `docs/figures/`; real-catalogue outputs use the `_real` suffix. The original source code and academic interfaces retain their Spanish terminology.

### Verification

```bash
PYTHONPATH=. python verificar_modelo.py
PYTHONPATH=. python -m unittest discover -s tests -v
```

The 21-test suite covers architectural concordance, CPT validity, priors, exact inference, the information-gain identity, partial and corrupt evidence, calibration metrics, and frozen benchmark regression. The [CI workflow](.github/workflows/ci.yml) is configured to run these checks on pushes and pull requests using Python 3.14.

The official CP-01–CP-04 scenarios are preserved. For CP-04 the implemented CPTs prioritize light-curve shape (0.5183 bits), followed by X-ray emission (0.1016 bits) and line width (0.0626 bits). The secondary ordering differs from the original design expectation; the CPTs have not been tuned to force that ordering.

## Architecture

The original Model–View–Controller design is preserved, including `AstronomicalAlert` and `DiagnosisResult` DTOs.

```text
src/
  model/          # Bayesian network, exact inference and DTOs
  controller/     # Diagnosis orchestration, data loading and validation
  view/           # Console and Streamlit interfaces
scripts/          # Catalogue ETL, evaluation and calibration
data/             # Frozen datasets, metadata and official test cases
reports/          # Machine-readable experimental results
docs/             # Academic design documents and scientific figures
tests/            # Unit, mathematical and experimental regression tests
```

## Limitations

- The CPTs are design assumptions, not parameters learned or calibrated on a representative training population. The synthetic and real results are not directly comparable estimates of generalization performance.
- The real dataset is class- and source-selected: all 35 AGN have X-ray measurements classified as intense, and no other class has X-ray measurements. Variable-star reference labels come from ALeRCE classifications rather than independent spectroscopic confirmations. Selection and evidence availability can confound the measured performance.
- No real object has host morphology, galactocentric radius or line width available as evidence. Catalogue-derived light-curve and colour proxies are incomplete physical characterizations.
- E(B-V) is used for evaluation stratification, not as direct diagnostic evidence. Line-of-sight dust estimates need not equal local source extinction. ETL metadata and evaluation use different low/moderate boundaries (0.15 vs 0.10; both use 0.50 for severe), so their group counts are not interchangeable.
- The X-ray luminosity conversion uses a Hubble-law distance approximation, which is limited at high redshift. Apparent magnitude also depends on distance, which is not an explicit node in the DAG.
- The planner ignores observation cost, instrument availability and scheduling. No prospective follow-up or unknown-class detection has been demonstrated. The causal graph encodes hypotheses, not empirically identified causal effects.

## Authorship and academic context

This is a collaborative coursework project by Anxo Grandal Lama and Hugo Martínez Estévez. The architecture and design documentation, implementation and experiments should be credited to the project team unless individual contributions are separately established. The original academic design documents remain in Spanish. No third-party data or software is relicensed by this README; consult the respective sources for reuse conditions.

## Observational Evidence Audit

The final evaluation includes exploratory ablation
experiments on the frozen synthetic and real catalogues.
Selected observables are withheld without changing the
Bayesian network, its CPTs, or the evaluated objects.

Run the audit from the repository root:

    PYTHONPATH=. python scripts/audit_observational_evidence.py

Results are stored in reports/evidence_audit.json.

An optional ALeRCE periodicity feasibility study is
available through scripts/periodicity_pilot.py.
It requires network access. The aggregate results are
provided in reports/periodicity_pilot_summary.json.
Raw external feature responses are excluded from
distribution.

These experiments identify model limitations; they do
not establish an independently validated improvement
in predictive performance.
