# SPARC raw data (Stage 1)

Place official SPARC Newtonian mass-model files here, or run ingestion to download automatically:

```bash
python -m src.data_ingestion --config configs/ngc2403_radial.yaml
```

## Expected files

| File | Source |
|------|--------|
| `MassModels_Lelli2016c.mrt` | [SPARC mass models](https://astroweb.case.edu/SPARC/MassModels_Lelli2016c.mrt) |
| `Rotmod_LTG.zip` (optional fallback) | [SPARC rotmod archive](https://astroweb.case.edu/SPARC/Rotmod_LTG.zip) |

Large raw archives are **not** committed to git. Only this README and `.gitkeep` are tracked.

## Citation

Lelli, F., McGaugh, S. S., & Schombert, J. M. 2016, AJ, 152, 157 (SPARC; Lelli+2016c)
