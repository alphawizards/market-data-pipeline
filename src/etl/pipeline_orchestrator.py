"""Pipeline orchestrator shared logic."""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional

from src.config import settings
from src.monitoring.logger import get_logger

logger = logging.getLogger(__name__)


@dataclass
class PipelineContext:
    job_id: Optional[int] = None
    job_type: str = ""
    start_time: datetime = None
    trading_date: Optional[datetime] = None
    chunk_info: Optional[Dict] = None
    metadata: Dict[str, Any] = None


class BasePipelineOrchestrator(ABC):
    def __init__(self):
        self.context = PipelineContext()

    def setup_context(
        self,
        job_type: str,
        trading_date: Optional[datetime] = None,
        chunk_info: Optional[Dict] = None,
    ):
        self.context = PipelineContext(
            job_type=job_type,
            start_time=datetime.utcnow(),
            trading_date=trading_date,
            chunk_info=chunk_info,
            metadata={},
        )

    def get_context(self) -> PipelineContext:
        return self.context

    @abstractmethod
    async def execute(self) -> Dict:
        pass

    async def run_with_logging(self, job_type: str, **kwargs) -> Dict:
        self.setup_context(job_type=job_type, **kwargs)
        logger.info(f"Starting pipeline: {job_type}", extra=self._get_log_context())

        try:
            result = await self.execute()
            result["duration_seconds"] = (
                datetime.utcnow() - self.context.start_time
            ).total_seconds()
            logger.info(f"Pipeline completed: {job_type}", extra=self._get_log_context(result))
            return result
        except Exception as e:
            logger.error(f"Pipeline failed: {job_type}", extra=self._get_log_context({"error": str(e)}))
            raise

    def _get_log_context(self, extra: Optional[Dict] = None) -> Dict:
        context = {
            "job_id": self.context.job_id,
            "job_type": self.context.job_type,
            "start_time": self.context.start_time.isoformat() if self.context.start_time else None,
            "trading_date": self.context.trading_date.isoformat() if self.context.trading_date else None,
            "chunk_info": self.context.chunk_info,
        }
        if extra:
            context.update(extra)
        return context


def create_pipeline_context(**kwargs) -> PipelineContext:
    return PipelineContext(**kwargs)
