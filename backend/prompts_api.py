"""
Prompts API for premium users to edit and test prompts.

This module provides endpoints to:
- GET /api/prompts - Get all prompts with current values
- GET /api/prompts/{prompt_name} - Get a single prompt
- PUT /api/prompts/{prompt_name} - Update a prompt
- POST /api/prompts/{prompt_name}/reset - Reset a prompt to default
- GET /api/prompts/{prompt_name}/history - Get version history
- POST /api/prompts/{prompt_name}/restore/{version} - Restore a version
- POST /api/prompts/reset-all - Reset all prompts to defaults
"""

import logging
from typing import Dict, Any, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from prompt_manager import (
    get_all_prompts,
    get_prompt,
    set_prompt,
    reset_prompt,
    reset_all_prompts,
    get_prompt_history,
    restore_prompt_version,
    get_prompt_logs,
    PROMPT_METADATA,
    DEFAULT_PROMPTS
)
from cache import cache

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/api/prompts", tags=["Prompts"])


class PromptUpdateRequest(BaseModel):
    """Request model for updating a prompt."""
    prompt_text: str


class PromptResponse(BaseModel):
    """Response model for a single prompt."""
    prompt_name: str
    current: str
    default: str
    is_custom: bool
    metadata: Dict[str, Any]


class AllPromptsResponse(BaseModel):
    """Response model for all prompts."""
    prompts: Dict[str, Dict[str, Any]]


@router.get("", response_model=AllPromptsResponse)
async def get_prompts():
    """
    Get all prompts with their current values and metadata.

    Returns all 4 prompts:
    - POLICY_QA_PROMPT
    - COMPARISON_SYNTHESIS_PROMPT
    - ROUTER_SYSTEM_PROMPT
    - GENERAL_QA_PROMPT

    Each prompt includes:
    - current: Current text (custom if set, else default)
    - default: Default text
    - is_custom: Whether custom prompt is active
    - metadata: Name, description, variables
    """
    try:
        prompts = get_all_prompts()
        return AllPromptsResponse(prompts=prompts)
    except Exception as e:
        logger.error(f"Error getting prompts: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/logs")
async def get_logs(prompt_name: Optional[str] = None, limit: int = 20):
    """
    Get recent prompt logs showing the actual formatted prompts sent to the LLM.

    Args:
        prompt_name: Optional filter — only logs for this prompt
        limit: Max entries to return (default 20, max 50)
    """
    try:
        limit = min(max(limit, 1), 50)
        logs = get_prompt_logs(prompt_name=prompt_name, limit=limit)
        return {"logs": logs, "count": len(logs)}
    except Exception as e:
        logger.error(f"Error getting prompt logs: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{prompt_name}")
async def get_single_prompt(prompt_name: str):
    """
    Get a single prompt by name.

    Args:
        prompt_name: One of POLICY_QA_PROMPT, COMPARISON_SYNTHESIS_PROMPT,
                    ROUTER_SYSTEM_PROMPT, GENERAL_QA_PROMPT
    """
    if prompt_name not in DEFAULT_PROMPTS:
        raise HTTPException(
            status_code=404,
            detail=f"Prompt not found: {prompt_name}. Valid prompts: {list(DEFAULT_PROMPTS.keys())}"
        )

    try:
        all_prompts = get_all_prompts()
        prompt_data = all_prompts[prompt_name]
        return PromptResponse(
            prompt_name=prompt_name,
            current=prompt_data["current"],
            default=prompt_data["default"],
            is_custom=prompt_data["is_custom"],
            metadata=prompt_data["metadata"]
        )
    except Exception as e:
        logger.error(f"Error getting prompt {prompt_name}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{prompt_name}")
async def update_prompt(prompt_name: str, request: PromptUpdateRequest):
    """
    Update a prompt with custom text.

    Args:
        prompt_name: Name of the prompt to update
        request: PromptUpdateRequest with new prompt_text

    Note: Changes take effect immediately for subsequent requests.
    """
    if prompt_name not in DEFAULT_PROMPTS:
        raise HTTPException(
            status_code=404,
            detail=f"Prompt not found: {prompt_name}. Valid prompts: {list(DEFAULT_PROMPTS.keys())}"
        )

    if not request.prompt_text or len(request.prompt_text.strip()) < 10:
        raise HTTPException(
            status_code=400,
            detail="Prompt text must be at least 10 characters"
        )

    try:
        success = set_prompt(prompt_name, request.prompt_text)
        if success:
            # Clear response cache so new prompt takes effect immediately
            cache.clear()
            logger.info(f"Prompt updated and cache cleared: {prompt_name}")
            return {
                "success": True,
                "message": f"Prompt '{prompt_name}' updated successfully. Cache cleared for immediate effect.",
                "prompt_name": prompt_name,
                "is_custom": True
            }
        else:
            raise HTTPException(status_code=400, detail="Failed to update prompt")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating prompt {prompt_name}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{prompt_name}/reset")
async def reset_single_prompt(prompt_name: str):
    """
    Reset a single prompt to its default value.

    Args:
        prompt_name: Name of the prompt to reset
    """
    if prompt_name not in DEFAULT_PROMPTS:
        raise HTTPException(
            status_code=404,
            detail=f"Prompt not found: {prompt_name}. Valid prompts: {list(DEFAULT_PROMPTS.keys())}"
        )

    try:
        success = reset_prompt(prompt_name)
        if success:
            # Clear response cache so default prompt takes effect immediately
            cache.clear()
            logger.info(f"Prompt reset to default and cache cleared: {prompt_name}")
            return {
                "success": True,
                "message": f"Prompt '{prompt_name}' reset to default. Cache cleared for immediate effect.",
                "prompt_name": prompt_name,
                "is_custom": False
            }
        else:
            raise HTTPException(status_code=400, detail="Failed to reset prompt")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resetting prompt {prompt_name}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reset-all")
async def reset_all():
    """
    Reset all prompts to their default values.
    """
    try:
        reset_all_prompts()
        # Clear response cache so default prompts take effect immediately
        cache.clear()
        logger.info("All prompts reset to defaults and cache cleared")
        return {
            "success": True,
            "message": "All prompts reset to defaults. Cache cleared for immediate effect."
        }
    except Exception as e:
        logger.error(f"Error resetting all prompts: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{prompt_name}/history")
async def get_prompt_history_endpoint(prompt_name: str, limit: int = 10):
    """
    Get version history for a prompt.

    Args:
        prompt_name: Name of the prompt
        limit: Maximum number of versions to return (default 10)

    Returns:
        List of version records with version number, text, timestamp, and action
    """
    if prompt_name not in DEFAULT_PROMPTS:
        raise HTTPException(
            status_code=404,
            detail=f"Prompt not found: {prompt_name}. Valid prompts: {list(DEFAULT_PROMPTS.keys())}"
        )

    try:
        history = get_prompt_history(prompt_name, limit)
        return {
            "prompt_name": prompt_name,
            "history": history,
            "count": len(history)
        }
    except Exception as e:
        logger.error(f"Error getting history for {prompt_name}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{prompt_name}/restore/{version}")
async def restore_prompt_endpoint(prompt_name: str, version: int):
    """
    Restore a specific version of a prompt.

    Args:
        prompt_name: Name of the prompt
        version: Version number to restore

    Note: This creates a new version with the restored content.
    """
    if prompt_name not in DEFAULT_PROMPTS:
        raise HTTPException(
            status_code=404,
            detail=f"Prompt not found: {prompt_name}. Valid prompts: {list(DEFAULT_PROMPTS.keys())}"
        )

    try:
        success = restore_prompt_version(prompt_name, version)

        if success:
            # Clear response cache so restored prompt takes effect immediately
            cache.clear()
            logger.info(f"Prompt {prompt_name} restored to version {version}, cache cleared")
            return {
                "success": True,
                "message": f"Prompt '{prompt_name}' restored to version {version}. Cache cleared for immediate effect.",
                "prompt_name": prompt_name,
                "restored_version": version
            }
        else:
            raise HTTPException(
                status_code=404,
                detail=f"Version {version} not found for prompt {prompt_name}"
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error restoring prompt {prompt_name} to version {version}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
