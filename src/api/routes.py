from fastapi import APIRouter, HTTPException

from src.schemas.project import GenerateProjectRequest, GenerateProjectResponse
from src.team.coding_team import GenerationFailed, run_coding_team

router = APIRouter()

@router.post("/projects/generate", response_model=GenerateProjectResponse)
def generate_project(payload: GenerateProjectRequest) -> GenerateProjectResponse:
    try:
        result = run_coding_team(payload)
    except GenerationFailed as exc:
        raise HTTPException(
            status_code=500,
            detail={
                "message": str(exc),
                "attempts": exc.attempts,
                "verify_summary": exc.last_verify.summary if exc.last_verify else "",
                "verify_log": (exc.last_verify.log[:4000] if exc.last_verify else ""),
            },
        )

    return GenerateProjectResponse(
        message="Projeto gerado com sucesso.",
        stack=result["stack"],
        output_dir=result["output_dir"],
        files=result["files"],
        agents_used=result["agents_used"],
        verify_passed=result["verify_passed"],
        verify_skipped=result["verify_skipped"],
        verify_summary=result["verify_summary"],
        verify_log=result["verify_log"],
        files_synced=result.get("files_synced", 0),
        attempts=result["attempts"],
        spec_summary=result.get("spec_summary", ""),
        stack_reason=result.get("stack_reason", ""),
    )
