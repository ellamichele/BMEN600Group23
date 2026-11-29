# Cross-region gene-expression prediction in brain tissue from held-out GTEx donors

**BMEN 600 — Group 23**  
Arai Jenkins, Dianna Prawdzik, Ella Stokowski, and Jake Gibbs

## Research question

**How accurately can gene expression in one human brain region predict expression in another in unseen GTEx donors, and how does predictive performance vary across region pairs?**

We used ridge regression to compare six prediction directions across three brain-region pairs. The goal was to assess regional expression proxies when direct target-region measurements are unavailable. Predictions were evaluated in donors excluded from model development.

## Repository files

| File | Purpose |
|---|---|
| [GTEx_Final_Analysis_.ipynb](GTEx_Final_Analysis_.ipynb) | Preprocessing, modelling, evaluation, sensitivity analysis, and figure generation. |
| [verify_table1.py](verify_table1.py) | Reconstructs Table 1 sex counts using expression-sample identifiers and public metadata. |
| [verification/](verification/) | Reconstructed counts and a verification report containing source links, hashes, and matching checks. |
| `README.md` | Data access, setup, reproduction instructions, and output mapping. |

The paper is submitted separately. Generated analysis files are saved in the runtime.

## Dataset and access

We used GTEx V11 gene-read-count data containing **3,030 tissue samples from 385 unique donors across 12 brain regions**. Cervical spinal cord was excluded. One donor is the independent case and may contribute samples from several regions.

- [Official GTEx expression downloads](https://gtexportal.org/home/downloads/adult-gtex/bulk_tissue_expression)
- [Exact input archive: gene_reads_GTEx.zip](https://github.com/ellamichele/BMEN600Group23/releases/download/v1.0-data/gene_reads_GTEx.zip)
- Release: `v1.0-data`
- SHA-256: `b5e3418a3b880796845a6bd5f7fd01f4856dfc97655bfb4fea6502c8721533b4`

Processed counts and public annotations do not require controlled-access authorization. Raw sequences and full donor metadata require separate authorization. Redistribution follows the [GTEx licence](https://gtexportal.org/home/license), including source acknowledgement, identification of the distributed version, and no implication of GTEx endorsement.

## Software and setup

Use a Google Colab Python CPU runtime. Required packages are NumPy, pandas, SciPy, scikit-learn, Matplotlib, Requests, threadpoolctl, and IPython.

If needed, install them before running the imports:

```python
%pip install numpy pandas scipy scikit-learn matplotlib requests threadpoolctl ipython
```

This installs unpinned versions. The notebook prints active versions and exports exact versions to `requirements.txt` and `audit/run_manifest.json`. The saved execution records Python 3.13.18 and scikit-learn 1.6.1.

## Run the analysis

1. Open [GTEx_Final_Analysis_.ipynb in Colab](https://colab.research.google.com/github/ellamichele/BMEN600Group23/blob/main/GTEx_Final_Analysis_.ipynb).
2. Connect to a CPU runtime and select **Runtime → Run all**.
3. The notebook downloads and verifies the archive. If downloading fails, upload it to `/content/gene_reads_GTEx.zip` and rerun the verification cell.
4. Confirm Section 5 reports `All 60 evaluations complete; donor separation and reciprocal matching verified.`
5. Let the remaining cells finish, then download the results and save the executed notebook.

Results use `/content/gtex_arai_results/`. Five repeated 80/20 donor holdouts use seeds 42, 142, 242, 342, and 442, with three-fold internal cross-validation. Gene selection and scaling use training donors. Seed 42 is the reference split.

## Outputs and paper mapping

Paths below are relative to the analysis results directory unless stated otherwise.

| Paper output | Generated output |
|---|---|
| Table 1 | Regional totals: `tables/table_1_dataset.csv`. Sex counts: repository file `verification/table_1_verified.csv`. |
| Table 2 | `tables/table_2_primary_reference.csv`. |
| Table 3 | Primary rows of `tables/table_3_split_sensitivity.csv`, plus the MAE/RMSE summary cell after Section 6. |
| Figure 1: reference prediction | `figures/figure_2_primary_prediction.png` and `.svg`. |
| Figure 2: sensitivity | `figures/figure_3_sensitivity.png` and `.svg`. |

Output filenames retain their original numbering. Section 6 generates figures; the final cell refines their layouts.

Download `/content/GTEx_Report.zip` for final figure layouts. `/content/GTEx_Arai_Results.zip` contains models, predictions, and audit records but is assembled before the final layout updates.

## Verify Table 1

The standalone script uses Python’s standard library:

```bash
python verify_table1.py --archive /path/to/gene_reads_GTEx.zip
```

Without `--archive`, it downloads the exact release. In Colab, upload the script and run:

```python
!python /content/verify_table1.py --archive /content/gene_reads_GTEx.zip --output-dir /content/table1_verification
```

Public metadata inputs:

- [Subject phenotypes](https://storage.googleapis.com/adult-gtex/annotations/v11/metadata-files/GTEx_Analysis_v11_Annotations_SubjectPhenotypesDS.txt)
- [SEX data dictionary](https://storage.googleapis.com/adult-gtex/annotations/v11/metadata-files/GTEx_Analysis_v11_Annotations_SubjectPhenotypesDD.xlsx)
- [Sample attributes](https://storage.googleapis.com/adult-gtex/annotations/v11/metadata-files/GTEx_Analysis_v11_Annotations_SampleAttributesDS.txt)

The script verifies hashes, matches donor identifiers to `SUBJID`, matches samples to `SAMPID`, checks tissue labels, and counts distinct donors using `SEX` codes 1 for male and 2 for female. Invalid, unmatched, or duplicate records stop verification.

All 12 regional rows matched the paper. Verification does not retrain prediction models.

## Analysis version

The original fitted analysis is documented in [commit c2123c2ca39d82e53c32b2bf0442428420ba09a6](https://github.com/ellamichele/BMEN600Group23/commit/c2123c2ca39d82e53c32b2bf0442428420ba09a6). Documentation and Table 1 verification updates preserve its modelling code and saved prediction outputs. The final submitted commit must be identified in the paper’s Data and Code Availability statement.
