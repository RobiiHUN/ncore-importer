def candidate_score(candidate):
    resolution = candidate.get("resolution")
    size = candidate["size_bytes"]
    rank = candidate["rank"]

    if isinstance(resolution, int) and resolution > 0:
        return (1, resolution, -rank, -size)

    return (0, 0, size, -rank)


def select_best(candidates):
    selected = {}

    for candidate in candidates:
        movie_id = candidate["tmdb_id"]
        score = candidate_score(candidate)

        previous = selected.get(movie_id)

        if previous is None or score > previous[0]:
            selected[movie_id] = (score, candidate)

    return sorted(
        [item[1] for item in selected.values()],
        key=lambda item: item["rank"]
    )
