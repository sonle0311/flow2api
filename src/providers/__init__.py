"""Providers other than Google Flow.

A provider owns a set of model ids. A request for one of those models is answered by the provider
and never reaches the Flow generation code; with every provider switched off, nothing in this package
runs and the Flow path is exactly what it was.
"""
