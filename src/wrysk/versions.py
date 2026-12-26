from wrysk.schema import Frozen


class DecisionVersions(Frozen):
    model: str = "outcome-models-v3"
    calibration: str = "probability-calibration-v1"
    economics: str = "economics-v1"
    policy: str = "economic-policy-v1"


class Versions(DecisionVersions):
    dataset: str = "synthetic-orders-v3"
    simulator: str = "synthetic-dgp-v3"
    features: str = "runtime-features-v2"
