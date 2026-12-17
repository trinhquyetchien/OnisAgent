"""CPU inference adapter for a linear intent model trained with CUDA.

Runtime only needs NumPy/SciPy and scikit-learn; PyTorch is required solely by
the training script. This keeps the FastAPI image independent of CUDA.
"""
from __future__ import annotations

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin


class GpuTrainedSoftmax(ClassifierMixin, BaseEstimator):
    def __init__(self, classes=None, coef=None, intercept=None):
        self.classes = classes
        self.coef = coef
        self.intercept = intercept

    def __sklearn_is_fitted__(self) -> bool:
        return self.classes is not None and self.coef is not None and self.intercept is not None

    def fit(self, X, y):
        raise RuntimeError("Train this estimator with scripts/training/train_kev_gpu.py")

    @property
    def classes_(self):
        return np.asarray(self.classes)

    def decision_function(self, X):
        return np.asarray(X @ np.asarray(self.coef).T + np.asarray(self.intercept))

    def predict_proba(self, X):
        scores = self.decision_function(X)
        scores -= scores.max(axis=1, keepdims=True)
        exp = np.exp(scores)
        return exp / exp.sum(axis=1, keepdims=True)

    def predict(self, X):
        return self.classes_[self.decision_function(X).argmax(axis=1)]
