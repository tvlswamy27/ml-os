"""Which stages a project goes through. The goal chosen in stage 1 decides the route."""

from mlos.guided.forecast import (
    ForecastData,
    ForecastEvaluate,
    ForecastFeatures,
    ForecastModel,
    ForecastRecommend,
    ForecastSplit,
    ForecastTask,
)
from mlos.guided.stages import STAGES, Data, Prepare, Problem
from mlos.guided.unsupervised import (
    AnomalyEvaluate,
    AnomalyModel,
    AnomalyTask,
    ClusterEvaluate,
    ClusterModel,
    ClusterTask,
    ReduceEvaluate,
    ReduceModel,
    ReduceTask,
    UnsupervisedRecommend,
)

FLOWS = {
    "predict": STAGES,
    "forecast": [Problem(), ForecastTask(), ForecastData(), ForecastSplit(), ForecastFeatures(), ForecastModel(),
                 ForecastEvaluate(), ForecastRecommend()],
    "cluster": [Problem(), ClusterTask(), Data(), Prepare(), ClusterModel(), ClusterEvaluate(), UnsupervisedRecommend()],
    "anomaly": [Problem(), AnomalyTask(), Data(), Prepare(), AnomalyModel(), AnomalyEvaluate(), UnsupervisedRecommend()],
    "reduce": [Problem(), ReduceTask(), Data(), Prepare(), ReduceModel(), ReduceEvaluate(), UnsupervisedRecommend()],
}


def stages_for(project):
    """The stages for this project. Until stage 1 is done the usual route is shown."""
    return FLOWS[project.values.get("goal", "predict")]
