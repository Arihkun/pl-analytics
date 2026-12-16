"""Independent Poisson goals model with L2-regularized team strengths."""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy.optimize import minimize
from scipy.special import gammaln


class PoissonGoalsModel:
    """Predict H/D/A probabilities from team attack/defence Poisson intensities."""

    def __init__(self, l2_reg: float = 0.1, max_goals: int = 12) -> None:
        self.l2_reg = float(l2_reg)
        self.max_goals = int(max_goals)
        self.team_to_idx: dict[str, int] = {}
        self.mu: float = 0.0
        self.home_adv: float = 0.0
        self.attack: np.ndarray = np.empty(0, dtype=np.float64)
        self.defence: np.ndarray = np.empty(0, dtype=np.float64)
        self.converged: bool = False

    def fit(self, matches: list[dict[str, Any]]) -> "PoissonGoalsModel":
        teams = sorted(
            {m["home_team"] for m in matches} | {m["away_team"] for m in matches}
        )
        self.team_to_idx = {team: idx for idx, team in enumerate(teams)}
        n_teams = len(teams)

        home_idx = np.array(
            [self.team_to_idx[m["home_team"]] for m in matches], dtype=np.int64
        )
        away_idx = np.array(
            [self.team_to_idx[m["away_team"]] for m in matches], dtype=np.int64
        )
        hg = np.array([m["home_goals"] for m in matches], dtype=np.float64)
        ag = np.array([m["away_goals"] for m in matches], dtype=np.float64)
        const_term = float(np.sum(gammaln(hg + 1.0) + gammaln(ag + 1.0)))

        # Parameters: [mu, home_adv, attack[0..T-1], defence[0..T-1]]
        x0 = np.zeros(2 + 2 * n_teams, dtype=np.float64)
        x0[0] = float(np.log(max(ag.mean(), 0.5)))
        x0[1] = 0.2

        reg = self.l2_reg

        def _nll_and_grad(params: np.ndarray) -> tuple[float, np.ndarray]:
            mu = params[0]
            h_adv = params[1]
            att = params[2 : 2 + n_teams]
            dfn = params[2 + n_teams :]

            eta_h = np.clip(mu + h_adv + att[home_idx] + dfn[away_idx], -10.0, 5.0)
            eta_a = np.clip(mu + att[away_idx] + dfn[home_idx], -10.0, 5.0)
            lam_h = np.exp(eta_h)
            lam_a = np.exp(eta_a)

            nll = float(
                np.sum(lam_h - hg * eta_h + lam_a - ag * eta_a)
                + const_term
                + 0.5 * reg * (np.sum(att**2) + np.sum(dfn**2))
            )

            err_h = lam_h - hg
            err_a = lam_a - ag

            grad = np.zeros_like(params)
            grad[0] = float(np.sum(err_h) + np.sum(err_a))
            grad[1] = float(np.sum(err_h))

            grad_att = np.zeros(n_teams, dtype=np.float64)
            grad_dfn = np.zeros(n_teams, dtype=np.float64)
            np.add.at(grad_att, home_idx, err_h)
            np.add.at(grad_att, away_idx, err_a)
            np.add.at(grad_dfn, away_idx, err_h)
            np.add.at(grad_dfn, home_idx, err_a)

            grad[2 : 2 + n_teams] = grad_att + reg * att
            grad[2 + n_teams :] = grad_dfn + reg * dfn
            return nll, grad

        res = minimize(
            _nll_and_grad,
            x0,
            jac=True,
            method="L-BFGS-B",
            options={"maxiter": 1000, "ftol": 1e-10},
        )
        if not res.success:
            raise RuntimeError(f"Poisson model did not converge: {res.message}")

        self.mu = float(res.x[0])
        self.home_adv = float(res.x[1])
        self.attack = res.x[2 : 2 + n_teams].copy()
        self.defence = res.x[2 + n_teams :].copy()
        self.converged = True
        return self

    def _team_params(self, team: str) -> tuple[float, float]:
        idx = self.team_to_idx.get(team)
        if idx is None:
            return 0.0, 0.0
        return float(self.attack[idx]), float(self.defence[idx])

    def predict_proba(self, matches: list[dict[str, Any]]) -> list[tuple[float, float, float]]:
        goals = np.arange(self.max_goals + 1, dtype=np.float64)
        log_fact = gammaln(goals + 1.0)
        out: list[tuple[float, float, float]] = []

        for match in matches:
            att_h, def_h = self._team_params(match["home_team"])
            att_a, def_a = self._team_params(match["away_team"])
            lam_h = float(np.exp(np.clip(self.mu + self.home_adv + att_h + def_a, -10.0, 5.0)))
            lam_a = float(np.exp(np.clip(self.mu + att_a + def_h, -10.0, 5.0)))

            pmf_h = np.exp(goals * np.log(lam_h) - lam_h - log_fact)
            pmf_a = np.exp(goals * np.log(lam_a) - lam_a - log_fact)
            pmf_h /= pmf_h.sum()
            pmf_a /= pmf_a.sum()

            joint = np.outer(pmf_h, pmf_a)
            p_home = float(np.tril(joint, k=-1).sum())
            p_draw = float(np.trace(joint))
            p_away = float(np.triu(joint, k=1).sum())
            total = p_home + p_draw + p_away
            out.append((p_home / total, p_draw / total, p_away / total))

        return out
