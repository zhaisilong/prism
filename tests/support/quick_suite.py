"""Compiler-independent modules intentionally included in the quick suite.

When adding a test, put compiler-independent cases in one of these modules,
or explicitly add the new module here. Real TeX integration stays in the full suite.
"""

QUICK_MODULES = (
    "catalog.test_catalog",
    "catalog.test_catalog_core",
    "catalog.test_template_docs",
    "catalog.test_template_details",
    "catalog.test_templates",
    "catalog.test_templates_compatibility",
    "workflows.test_refactor_compatibility",
    "security.test_public_export",
    "security.test_public_export_safety",
    "workflows.test_renderers",
    "workflows.test_runtime",
    "workflows.test_provenance",
    "workflows.test_build_scripts",
    "security.test_skill_install",
    "core.test_runner",
)

# Full-only modules contain TeX integration or workflow-wide compiler checks.
# Mixed modules remain here until their tests can be separated safely.
FULL_ONLY_MODULES = (
    "journals.test_advanced_science",
    "journals.test_angew",
    "journals.test_angew_bibliography",
    "workflows.test_bilingual",
    "journals.test_chemical_reviews",
    "journals.test_dyes",
    "journals.test_medicinal_chemistry",
    "journals.test_nar",
    "journals.test_nar_bibliography",
    "journals.test_nature_methods",
    "journals.test_nature_nmi_split",
    "workflows.test_paper_dependencies",
    "workflows.test_prism_layout",
    "journals.test_rsc_advances",
    "catalog.test_template_contracts",
    "workflows.test_workflows",
    "workflows.test_workflows_paper",
)
