# Clinical Boundary

Clinical features are disabled (`FOODTASTE_CLINICAL_FEATURES_ENABLED=false`) and are not dependencies of general nutrition behavior. No disease prediction, diagnosis, treatment advice, or traditional medicine claim is implemented.

Production clinical work requires a purpose-specific, legally obtained dataset with representative cohorts, defined inclusion/exclusion criteria, clinically meaningful labels and outcomes, missingness analysis, and documented provenance. Validation must include locked external test data, subgroup performance, calibration, clinically chosen operating points, failure analysis, and comparison with accepted practice.

Before exposure, independent clinical and regulatory review must define intended use, contraindications, human oversight, escalation, consent, and jurisdiction. Operations require versioned models/data, drift and subgroup monitoring, audit trails, incident response, rollback, periodic revalidation, and a controlled change process. A model probability alone is never evidence of clinical validity.