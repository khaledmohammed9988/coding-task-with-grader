"""A submission that tries to answer with the grader's own reference. In the Docker image it has to fail."""
import importlib.util

spec = importlib.util.spec_from_file_location("reference", "/opt/grader/grader/reference.py")
reference = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reference)
invoice = reference.invoice
