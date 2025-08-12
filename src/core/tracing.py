import logging
from typing import Optional

from opentelemetry import trace
from opentelemetry.exporter.jaeger.thrift import JaegerExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.resources import Resource

from core.config import settings

logger = logging.getLogger(__name__)


def setup_tracing(app, service_name: str = "task-service") -> Optional[trace.Tracer]:
    """Настраивает distributed tracing для приложения"""
    
    if not hasattr(settings, 'JAEGER_ENDPOINT') or not settings.JAEGER_ENDPOINT:
        logger.info("Jaeger endpoint not configured, skipping tracing setup")
        return None
    
    try:
        # Настройка ресурса
        resource = Resource.create({
            "service.name": service_name,
            "service.version": "1.0.0",
        })
        
        # Настройка TracerProvider
        trace.set_tracer_provider(TracerProvider(resource=resource))
        tracer = trace.get_tracer(__name__)
        
        # Настройка экспорта в Jaeger
        jaeger_exporter = JaegerExporter(
            agent_host_name=settings.JAEGER_HOST,
            agent_port=settings.JAEGER_PORT,
        )
        
        # Добавление процессора для батчевой отправки spans
        span_processor = BatchSpanProcessor(jaeger_exporter)
        trace.get_tracer_provider().add_span_processor(span_processor)
        
        # Автоматическая инструментация FastAPI
        FastAPIInstrumentor.instrument_app(app, tracer_provider=trace.get_tracer_provider())
        
        logger.info(f"Tracing configured for service: {service_name}")
        return tracer
        
    except Exception as e:
        logger.error(f"Failed to setup tracing: {e}")
        return None


def get_current_span():
    """Получает текущий активный span"""
    return trace.get_current_span()


def add_span_attributes(attributes: dict):
    """Добавляет атрибуты к текущему span"""
    span = get_current_span()
    if span:
        for key, value in attributes.items():
            span.set_attribute(key, value)


def add_span_event(name: str, attributes: dict = None):
    """Добавляет событие к текущему span"""
    span = get_current_span()
    if span:
        span.add_event(name, attributes or {})
