"""
Fairness & Equity Metrics for CITE Drop-Off Prediction
=======================================================
Computes fairness metrics by demographic group (sex, age_band, language).
"""

from typing import Dict, List, Any
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score


class FairnessAnalyzer:
    """Analyzes model fairness across demographic groups."""
    
    def __init__(self, disparity_threshold: float = 0.10):
        self.disparity_threshold = disparity_threshold
    
    def compute_group_metrics(
        self, y_true: np.ndarray, y_pred: np.ndarray, group_mask: np.ndarray, threshold: float = 0.5
    ) -> Dict[str, float]:
        """Compute metrics for a demographic group."""
        if group_mask.sum() < 10:
            return {'auc': None, 'precision_at_k': None, 'fpr': None, 'fnr': None, 'count': int(group_mask.sum())}
        
        y_true_g = y_true[group_mask]
        y_pred_g = y_pred[group_mask]
        y_binary = (y_pred_g >= threshold).astype(int)
        
        metrics = {'count': int(group_mask.sum())}
        try:
            metrics['auc'] = roc_auc_score(y_true_g, y_pred_g) if len(np.unique(y_true_g)) > 1 else None
        except:
            metrics['auc'] = None
        
        # Precision at K (top 20%)
        k = max(1, int(len(y_pred_g) * 0.2))
        top_k = np.argsort(y_pred_g)[-k:]
        metrics['precision_at_k'] = y_true_g.iloc[top_k].mean() if hasattr(y_true_g, 'iloc') else y_true_g[top_k].mean()
        
        # FPR and FNR
        positives = (y_true_g == 1)
        negatives = (y_true_g == 0)
        metrics['fpr'] = (y_binary[negatives] == 1).mean() if negatives.sum() > 0 else 0.0
        metrics['fnr'] = (y_binary[positives] == 0).mean() if positives.sum() > 0 else 0.0
        
        return metrics
    
    def analyze_by_group(
        self, df: pd.DataFrame, y_true_col: str, y_pred_col: str, group_col: str
    ) -> List[Dict[str, Any]]:
        """Compute fairness metrics for each value in a group column."""
        results = []
        overall_auc = None
        
        try:
            overall_auc = roc_auc_score(df[y_true_col], df[y_pred_col])
        except:
            pass
        
        for group_val in df[group_col].unique():
            mask = df[group_col] == group_val
            metrics = self.compute_group_metrics(df[y_true_col], df[y_pred_col], mask.values)
            
            disparity = False
            if metrics['auc'] and overall_auc:
                disparity = abs(metrics['auc'] - overall_auc) > self.disparity_threshold
            
            results.append({
                'group_name': group_col,
                'group_value': str(group_val),
                'disparity_flag': disparity,
                **metrics
            })
        
        return results
    
    def generate_report(
        self, df: pd.DataFrame, y_true_col: str, y_pred_col: str, output_path: str = None
    ) -> Dict[str, Any]:
        """Generate full fairness report."""
        report = {
            'by_sex': self.analyze_by_group(df, y_true_col, y_pred_col, 'sex') if 'sex' in df.columns else [],
            'by_age_band': self.analyze_by_group(df, y_true_col, y_pred_col, 'age_band') if 'age_band' in df.columns else [],
            'by_language': self.analyze_by_group(df, y_true_col, y_pred_col, 'language') if 'language' in df.columns else [],
        }
        
        all_groups = report['by_sex'] + report['by_age_band'] + report['by_language']
        report['overall_disparity'] = any(g.get('disparity_flag', False) for g in all_groups)
        report['threshold'] = self.disparity_threshold
        
        if output_path:
            self._write_markdown_report(report, output_path)
        
        return report
    
    def _write_markdown_report(self, report: Dict, path: str):
        lines = ["# Fairness Report\n"]
        lines.append(f"Disparity threshold: {report['threshold']}\n")
        lines.append(f"Overall disparity detected: {'⚠️ YES' if report['overall_disparity'] else '✓ No'}\n")
        
        for group_name in ['by_sex', 'by_age_band', 'by_language']:
            if report[group_name]:
                lines.append(f"\n## {group_name.replace('by_', '').title()}\n")
                lines.append("| Group | Count | AUC | Precision@K | FPR | FNR | Disparity |")
                lines.append("|-------|-------|-----|-------------|-----|-----|-----------|")
                for g in report[group_name]:
                    flag = "⚠️" if g.get('disparity_flag') else "✓"
                    auc = f"{g['auc']:.3f}" if g.get('auc') else "N/A"
                    prec = f"{g['precision_at_k']:.3f}" if g.get('precision_at_k') else "N/A"
                    fpr = f"{g['fpr']:.3f}" if g.get('fpr') is not None else "N/A"
                    fnr = f"{g['fnr']:.3f}" if g.get('fnr') is not None else "N/A"
                    lines.append(f"| {g['group_value']} | {g['count']} | {auc} | {prec} | {fpr} | {fnr} | {flag} |")
        
        with open(path, 'w') as f:
            f.write('\n'.join(lines))


def compute_fairness_metrics(features_csv: str, predictions_csv: str = None, output_path: str = None):
    """Convenience function to compute fairness metrics."""
    df = pd.read_csv(features_csv)
    
    if predictions_csv:
        preds = pd.read_csv(predictions_csv)
        df = df.merge(preds, on='participant_id')
    
    if 'y_pred' not in df.columns:
        df['y_pred'] = np.random.rand(len(df))  # Mock for testing
    
    analyzer = FairnessAnalyzer()
    return analyzer.generate_report(df, 'dropout_within_30d_flag', 'y_pred', output_path)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--features", required=True)
    parser.add_argument("--output", default="docs/fairness.md")
    args = parser.parse_args()
    compute_fairness_metrics(args.features, output_path=args.output)
