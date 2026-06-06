"""Tests for Stage 4 full model comparison table."""

from src.models.mond_baseline import build_stage4_comparison


def test_stage4_comparison_six_models(tmp_path):
    repo = tmp_path
    bary_path = repo / "baryonic_metrics.csv"
    bary_path.write_text(
        "galaxy_id,model_name,ml_disk,ml_bulge,n_points,rmse_kms,mae_kms,"
        "weighted_rmse_kms,chi_square,reduced_chi_square,aic,bic,"
        "mean_residual_kms,median_residual_kms,max_abs_residual_kms,"
        "mean_frac_missing_acceleration,median_frac_missing_acceleration,"
        "min_radius_kpc,max_radius_kpc,parameter_count\n"
        "NGC2403,baryonic_only,0.5,0.5,10,50,45,8,100,100,100,100,"
        "45,45,60,0.5,0.5,0.1,20,0\n",
        encoding="utf-8",
    )
    halo_path = repo / "halo_metrics.csv"
    halo_path.write_text(
        "galaxy_id,model_name,ml_disk,ml_bulge,n_points,parameter_count,"
        "param_v_scale_kms,param_r_scale_kpc,rmse_kms,mae_kms,weighted_rmse_kms,"
        "chi_square,reduced_chi_square,aic,bic,mean_residual_kms,median_residual_kms,"
        "max_abs_residual_kms,mean_frac_model_residual,median_frac_model_residual,"
        "min_radius_kpc,max_radius_kpc,optimizer_status,optimizer_message\n"
        "NGC2403,nfw,0.5,0.5,10,2,100,5,5,4,2,20,2,24,28,1,1,2,0.01,0.01,0.1,20,1,ok\n"
        "NGC2403,burkert,0.5,0.5,10,2,90,6,7,6,2.5,30,3,34,38,2,2,3,0.02,0.02,0.1,20,1,ok\n",
        encoding="utf-8",
    )
    mond_rows = [
        {
            "galaxy_id": "NGC2403", "model_name": "rar_canonical",
            "ml_disk": 0.5, "ml_bulge": 0.5, "parameter_count": 0,
            "rmse_kms": 6.0, "mae_kms": 5.0, "chi_square": 25.0,
            "reduced_chi_square": 2.5, "aic": 25.0, "bic": 25.0,
            "notes": "canonical",
        },
        {
            "galaxy_id": "NGC2403", "model_name": "mond_simple_canonical",
            "ml_disk": 0.5, "ml_bulge": 0.5, "parameter_count": 0,
            "rmse_kms": 6.5, "mae_kms": 5.5, "chi_square": 28.0,
            "reduced_chi_square": 2.8, "aic": 28.0, "bic": 28.0,
            "notes": "canonical",
        },
        {
            "galaxy_id": "NGC2403", "model_name": "mond_standard_canonical",
            "ml_disk": 0.5, "ml_bulge": 0.5, "parameter_count": 0,
            "rmse_kms": 6.2, "mae_kms": 5.2, "chi_square": 26.0,
            "reduced_chi_square": 2.6, "aic": 26.0, "bic": 26.0,
            "notes": "canonical",
        },
    ]
    rows = build_stage4_comparison(bary_path, halo_path, mond_rows)
    assert len(rows) == 6
    names = {r["model_name"] for r in rows}
    assert "baryonic_only" in names
    assert "nfw" in names
    assert "burkert" in names
    assert "rar_canonical" in names
    mond_canonical = [r for r in rows if r["model_name"].endswith("_canonical")]
    assert all(r["parameter_count"] == 0 for r in mond_canonical)
    assert all(float(r["delta_aic_vs_best"]) >= 0 for r in rows)
    assert any(float(r["delta_aic_vs_best"]) == 0 for r in rows)
