"""Regression tests for C11 (body/caption numeric consistency).

C11 compares the first decimal ``from A to B`` range in the sentence
that cites a figure or table against the first such range in that
float's caption. The motivating defect is real: AgentCompose's
ablation text said productivity TSR rose ``from 0.06 to 0.30`` while
the figure caption said ``from 0.145 to 0.300``. Both cannot be the
baseline; a reviewer cannot tell which number the figure plots.

Scope is deliberately narrow to stay low-false-positive:
  - only ranges anchored by the word ``from`` and closed by ``to``;
  - only decimal values (integer ranges are often task counts);
  - only floats the body actually references;
  - tolerance is half a unit in the least precise operand, so
    0.30 vs 0.300 is equal but 0.06 vs 0.145 is not.
"""

from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.tmaudit.templates import verify_TEMPLATE


TEX_MISMATCH = r"""
\begin{document}
Figure~\ref{fig:ablation} shows that productivity TSR jumps from 0.06
(Native FC baseline) to 0.30 even with $n_{\text{synthetic}}=0$.

\begin{figure}[t]
    \centering
    \includegraphics[width=0.42\textwidth]{figures/fig4_ablation.pdf}
    \caption{Effect of synthetic chain augmentation. Productivity TSR
    improves from 0.145 to 0.300 with even $n=0$ synthetic chains.}
    \label{fig:ablation}
\end{figure}
\end{document}
"""

TEX_MATCH_ROUNDED = r"""
\begin{document}
Figure~\ref{fig:ablation} shows that productivity TSR jumps from 0.145
to 0.30 even with $n=0$.

\begin{figure}[t]
    \centering
    \includegraphics{figures/fig4_ablation.pdf}
    \caption{Productivity TSR improves from 0.145 to 0.300.}
    \label{fig:ablation}
\end{figure}
\end{document}
"""

TEX_INTEGER_RANGE = r"""
\begin{document}
Table~\ref{tab:sizes} covers runs from 3 to 5 tasks.

\begin{table}[t]
    \caption{We sweep from 4 to 6 tasks.}
    \label{tab:sizes}
\end{table}
\end{document}
"""

TEX_CAPTION_WITHOUT_RANGE = r"""
\begin{document}
Figure~\ref{fig:ablation} shows a rise from 0.06 to 0.30.

\begin{figure}[t]
    \centering
    \includegraphics{figures/fig4_ablation.pdf}
    \caption{Productivity TSR across synthetic-chain counts.}
    \label{fig:ablation}
\end{figure}
\end{document}
"""

TEX_TABLE_MISMATCH = r"""
\begin{document}
Table~\ref{tab:main} reports that the baseline moves from 0.27 to 0.43
on the validation split.

\begin{table}[t]
    \caption{TSR moves from 0.25 to 0.43 across splits.}
    \label{tab:main}
\end{table}
\end{document}
"""

TEX_UNCITED_FLOAT = r"""
\begin{document}
We vary the budget from 0.10 to 0.90 in the appendix.

\begin{figure}[t]
    \centering
    \includegraphics{figures/fig4_ablation.pdf}
    \caption{Productivity TSR improves from 0.145 to 0.300.}
    \label{fig:ablation}
\end{figure}
\end{document}
"""


def test_c11_flags_body_caption_range_mismatch():
    findings = verify_TEMPLATE.check_c11_numeric_consistency(TEX_MISMATCH)
    assert len(findings) == 1
    cat, msg, line = findings[0]
    assert cat == "C11"
    assert line == 3  # the sentence starts on line 3
    assert "0.06" in msg and "0.30" in msg
    assert "0.145" in msg and "0.300" in msg
    assert "fig:ablation" in msg


def test_c11_accepts_matching_ranges_with_rounding():
    assert verify_TEMPLATE.check_c11_numeric_consistency(TEX_MATCH_ROUNDED) == []


def test_c11_ignores_integer_ranges():
    """Integer ranges are usually counts, not the reported metric."""
    assert verify_TEMPLATE.check_c11_numeric_consistency(TEX_INTEGER_RANGE) == []


def test_c11_ignores_caption_without_range():
    """No caption range means there is nothing to compare against."""
    assert verify_TEMPLATE.check_c11_numeric_consistency(TEX_CAPTION_WITHOUT_RANGE) == []


def test_c11_checks_table_captions():
    findings = verify_TEMPLATE.check_c11_numeric_consistency(TEX_TABLE_MISMATCH)
    assert len(findings) == 1
    cat, msg, _ = findings[0]
    assert cat == "C11"
    assert "tab:main" in msg
    assert "0.27" in msg and "0.25" in msg


def test_c11_ignores_uncited_float():
    """A float the body never references is out of scope."""
    assert verify_TEMPLATE.check_c11_numeric_consistency(TEX_UNCITED_FLOAT) == []


# =====================================================================
# C11 sub-check 2: body claims vs table cells
# =====================================================================

TEX_TABLE_MISMATCH_CLAIMS = r"""
\begin{document}
Table~\ref{tab:main} reports the headline results. Three observations:

\begin{enumerate}
    \item All baseline template agents peak at TSR = 0.27 on the validation split.
    \item Mean TSR on the productivity split is 0.37 for the four baseline agents and 0.45 for ChainAware.
    \item DeepSeek-FC reaches 0.24 in-distribution but drops on other splits.
    \item Under strict scoring ChainAware falls to 0.205 in the supplementary table.
\end{enumerate}

\begin{table}[t]
    \begin{tabular}{lrr}
        Agent & Val & Productivity \\
        ReAct & 0.25 [0.22, 0.27] & 0.51 \\
        Native FC & 0.25 [0.22, 0.27] & 0.18 \\
        Reflexion & 0.25 [0.22, 0.27] & 0.51 \\
        Plan-Execute & 0.25 [0.22, 0.27] & 0.10 \\
        \textbf{ChainAware (Ours)} & \textbf{1.00} & 0.39 \\
        DeepSeek-FC (LLM) & 0.155 [0.110, 0.205] & 0.020 \\
    \end{tabular}
    \caption{TSR by split.}
    \label{tab:main}
\end{table}
\end{document}
"""

TEX_TABLE_MATCHING_CLAIMS = r"""
\begin{document}
Table~\ref{tab:main} reports the headline results. Three observations:

\begin{enumerate}
    \item All baseline template agents peak at TSR = 0.25 on the validation split.
    \item Mean TSR on the productivity split is 0.33 for the four baseline agents and 0.39 for ChainAware.
    \item DeepSeek-FC reaches 0.155 in-distribution but drops on other splits.
\end{enumerate}

\begin{table}[t]
    \begin{tabular}{lrr}
        Agent & Val & Productivity \\
        ReAct & 0.25 [0.22, 0.27] & 0.51 \\
        Native FC & 0.25 [0.22, 0.27] & 0.18 \\
        Reflexion & 0.25 [0.22, 0.27] & 0.51 \\
        Plan-Execute & 0.25 [0.22, 0.27] & 0.10 \\
        \textbf{ChainAware (Ours)} & \textbf{1.00} & 0.39 \\
        DeepSeek-FC (LLM) & 0.155 [0.110, 0.205] & 0.020 \\
    \end{tabular}
    \caption{TSR by split.}
    \label{tab:main}
\end{table}
\end{document}
"""


def test_c11_flags_peak_mean_and_entity_table_claims():
    findings = verify_TEMPLATE.check_c11_numeric_consistency(
        TEX_TABLE_MISMATCH_CLAIMS)
    msgs = "\n".join(m for _, m, _ in findings)
    assert len(findings) == 4
    assert all(c == 'C11' for c, _, _ in findings)
    # peak on validation: claimed 0.27, baseline cells are all 0.25
    assert '0.27' in msgs and '0.25' in msgs
    # mean productivity: claimed 0.37, cells average 0.325
    assert '0.37' in msgs and '0.325' in msgs
    # "0.45 for ChainAware": productivity cell is 0.39
    assert '0.45' in msgs and '0.39' in msgs
    # DeepSeek-FC reaches 0.24: no cell in its row is 0.24
    assert '0.24' in msgs and 'DeepSeek-FC' in msgs
    # strict-scoring claim is attributed to another table: out of scope
    assert '0.205' not in msgs


def test_c11_accepts_matching_table_claims():
    assert verify_TEMPLATE.check_c11_numeric_consistency(
        TEX_TABLE_MATCHING_CLAIMS) == []


# =====================================================================
# C11 sub-check 2: explicit other-table citation guard
# =====================================================================

TEX_CROSSREF_CLAIM = r"""
\begin{document}
Table~\ref{tab:sub} decomposes the result. DeepSeek-FC reaches 0.155
in-distribution (Table~\ref{tab:main}) but drops afterwards.

\begin{table}[t]
    \begin{tabular}{lrr}
        Agent & All & True substitution \\
        DeepSeek-FC & 0.21 & 0.26 \\
    \end{tabular}
    \caption{Decomposition.}
    \label{tab:sub}
\end{table}

\begin{table}[t]
    \begin{tabular}{lrr}
        Agent & Val & Productivity \\
        DeepSeek-FC & 0.155 & 0.020 \\
    \end{tabular}
    \caption{Main results.}
    \label{tab:main}
\end{table}
\end{document}
"""


def test_c11_entity_claim_citing_other_table_is_not_compared_here():
    """The sentence names tab:main explicitly; comparing it against the
    region table (tab:sub) is the checker's error, not the author's."""
    assert verify_TEMPLATE.check_c11_numeric_consistency(
        TEX_CROSSREF_CLAIM) == []
