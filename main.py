from src.schemas.project import GenerateProjectRequest
from src.team.coding_team import run_coding_team


def main() -> None:
    description = input("Descreva o projeto que você deseja gerar: ").strip()

    payload = GenerateProjectRequest(
        description=description,
        output_dir="generated-projects/generated-project",
    )

    result = run_coding_team(payload)

    print(f"Projeto gerado em: {result['output_dir']}")
    print("Arquivos principais:")

    for file in result["files"]:
        print(f"- {file}")


if __name__ == "__main__":
    main()
