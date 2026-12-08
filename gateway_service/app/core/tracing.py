from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, ConsoleSpanExporter


def configure_tracing(service_name: str):
    """Configure OpenTelemetry tracing for a service."""

    resource = Resource.create({
        "service.name": service_name
    })

    provider = TracerProvider(resource=resource)

    # Print generated spans in the container console.
    provider.add_span_processor(
        SimpleSpanProcessor(ConsoleSpanExporter())
    )

    trace.set_tracer_provider(provider)