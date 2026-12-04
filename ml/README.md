# Learned routing boundary
No trained model is currently shipped. Future training code and artifact manifests belong here; runtime inference is called through a narrow routing interface. Each artifact must identify feature version, training dataset revision, split hashes, calibration method, validation policy and held-out metrics. A rule router must never be labeled a learned router.
