"""003b low-rank interface compression for validated 002 causal maps."""

from platonic_swarm.dimreduce.rank_maps import (
    RANK_GRID,
    clip_compression_grid,
    clip_rank_grid,
    fit_full_and_truncate,
    interface_bytes,
    interface_storage_report,
    matched_random_orthonormal_map,
    matched_random_projection_of_alignment,
    matched_random_subspace_map,
    operator_rank,
    shuffled_full_maps,
    shuffled_rank_maps,
    source_pca_then_map,
    verify_factorized_matches_dense,
)
from platonic_swarm.dimreduce.stats import decide_rank_retention, select_rank_on_development

__all__ = [
    "RANK_GRID",
    "clip_compression_grid",
    "clip_rank_grid",
    "decide_rank_retention",
    "fit_full_and_truncate",
    "interface_bytes",
    "interface_storage_report",
    "matched_random_orthonormal_map",
    "matched_random_projection_of_alignment",
    "matched_random_subspace_map",
    "operator_rank",
    "select_rank_on_development",
    "shuffled_full_maps",
    "shuffled_rank_maps",
    "source_pca_then_map",
    "verify_factorized_matches_dense",
]
