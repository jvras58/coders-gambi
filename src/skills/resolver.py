from agno.skills import Skills, LocalSkills

BASE_SKILLS = [
    "skills/base/architecture-patterns",
    "skills/base/code-standards",
    "skills/base/documentation-template",
]

STACK_SKILLS = {
    "fastapi-api": "skills/stacks/fastapi-api",
    "next-shadcn": "skills/stacks/next-shadcn",
}

DATABASE_SKILLS = {
    "postgres": "skills/databases/postgres",
    "sqlite": "skills/databases/sqlite",
}

FEATURE_SKILLS = {
    "auth": "skills/features/auth",
    "crud": "skills/features/crud",
    "docker-compose": "skills/features/docker-compose",
}


def infer_stack(description: str, stack: str | None) -> str:
    if stack:
        return stack

    normalized = description.lower()

    if "next" in normalized or "shadcn" in normalized or "react" in normalized:
        return "next-shadcn"

    if "fastapi" in normalized or "api" in normalized or "python" in normalized:
        return "fastapi-api"

    return "fastapi-api"


def resolve_skill_paths(
    stack: str,
    features: list[str],
    database: str | None,
) -> list[str]:
    paths = list(BASE_SKILLS)

    if stack in STACK_SKILLS:
        paths.append(STACK_SKILLS[stack])

    if database and database in DATABASE_SKILLS:
        paths.append(DATABASE_SKILLS[database])

    for feature in features:
        if feature in FEATURE_SKILLS:
            paths.append(FEATURE_SKILLS[feature])

    return paths


def build_skills(
    stack: str,
    features: list[str],
    database: str | None,
) -> Skills:
    skill_paths = resolve_skill_paths(
        stack=stack,
        features=features,
        database=database,
    )

    return Skills(
        loaders=[
            LocalSkills(path)
            for path in skill_paths
        ]
    )
