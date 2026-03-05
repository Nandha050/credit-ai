"""Train the risk scoring model with synthetic data."""

import logging
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from app.pipelines.model_training import train_model

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )
    results = train_model()
    print("\n✅ Model training complete!")
    print(f"   RMSE:       {results['rmse']}")
    print(f"   CV RMSE:    {results['cv_rmse']}")
    print(f"   Train size: {results['n_train']}")
    print(f"   Test size:  {results['n_test']}")
    print(f"   Model path: {results['model_path']}")
    print("\n   Top features:")
    sorted_feat = sorted(results["feature_importance"].items(), key=lambda x: x[1], reverse=True)
    for feat, imp in sorted_feat[:5]:
        print(f"   - {feat}: {imp:.4f}")
