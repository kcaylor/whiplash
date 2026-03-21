# Detecting Compound Drought-Flood Events in Sub-Saharan Africa Using Attractor Velocity Anomalies

## 1. Problem Statement

Compound drought-flood events — rapid transitions from severe moisture
deficit to destructive flooding within a single growing season — represent
one of the most damaging hydroclimatic hazards facing Sub-Saharan African
agriculture. These whiplash events are particularly devastating because
they compound losses: crops weakened by drought are then destroyed by
flooding, and communities still recovering from one shock are hit by
another. The 2010–2011 East African crisis, the 2015–2017 Southern African
El Niño-to-La Niña transition, and the 2019–2020 Horn of Africa
drought-to-flood sequence collectively affected tens of millions of people
and caused billions of dollars in agricultural losses.

Existing detection methods — principally the Standardized Precipitation
Index (SPI), the Standardized Precipitation-Evapotranspiration Index
(SPEI), and percentile-based soil moisture thresholds — identify drought
and flood conditions independently but struggle with the transition
itself. These threshold-based approaches fire whenever conditions cross
fixed statistical boundaries, which means they routinely trigger during
normal seasonal onsets (the transition from dry season to wet season) that
look statistically similar to the onset phase of a genuine compound event.
This conflation of normal seasonality with anomalous whiplash produces
false positives that undermine the utility of early warning systems.

The fundamental limitation is that threshold methods analyze individual
time points in isolation. They ask "is this value extreme?" rather than
"is this trajectory anomalous?" A compound event is defined by its
dynamics — the rate, direction, and context of the transition — not merely
by the magnitude of the endpoint values.

## 2. Framework: Attractor-Based Velocity Anomaly Detection

We propose a dynamical systems approach to compound event detection. The
core insight is that soil moisture evolves on a low-dimensional attractor:
when plotted in delay-coordinate space (SM(t), SM(t−τ), SM(t−2τ)), the
system traces a characteristic seasonal loop. Normal years follow this
loop at a predictable speed; compound events are anomalously fast
traversals through specific regions of the attractor.

The method proceeds in three steps. First, we reconstruct the attractor
using Takens’ delay embedding theorem, selecting the embedding dimension
E and time delay τ via the simplex projection skill criterion from
Empirical Dynamic Modeling (EDM). Second, we estimate the local velocity
field on the attractor surface using S-map (Sequential Locally Weighted
Global Linear Maps) to compute the Jacobian matrix at each time step.
The eigenvalues and eigenvectors of the Jacobian encode the expected
direction and speed of the system’s evolution at each point in state
space. Third, we define a velocity anomaly metric — the whiplash index —
as the magnitude of the deviation between the observed velocity vector
and the expected velocity vector from the seasonal climatology.

This metric is zero when the system evolves exactly as expected for that
time of year and phase of the seasonal cycle. It spikes when the system
accelerates, decelerates, or changes direction relative to the
climatological expectation. Crucially, normal seasonal onsets — even
strong ones — follow the expected trajectory and produce low velocity
anomalies, while genuine compound events involve trajectory departures
that produce high anomalies. This is the key discriminating property
that conventional threshold methods lack (see Figure 1 for a visual
explanation).

## 3. Results: Case Study Events

We applied the velocity anomaly method to three documented compound
drought-flood events spanning different regions and climate drivers across
Sub-Saharan Africa. Figure 2 presents the full proof-of-concept results.

**East Africa 2010–2011.** This event, driven by La Niña and a negative
Indian Ocean Dipole, produced three failed rainy seasons followed by
destructive Deyr flooding. The attractor trajectory (Figure 2, row 1,
column 1) shows a dramatic departure from the normal seasonal loop during
the transition period. The velocity method detected the compound
transition, and the 3D attractor clearly distinguishes the event year
from the control year (2013).

**Southern Africa 2015–2017.** The strong El Niño drought followed by
Cyclone Dineo flooding represents a multi-year compound sequence. The
attractor reconstruction captures the extended drought period as a
prolonged residence in the low-moisture region of state space, with the
flood recovery tracing an anomalously rapid return trajectory.

**East Africa 2019–2020.** A rapid transition driven by the strong
positive Indian Ocean Dipole. The velocity method identifies this event
as an anomalous acceleration through the attractor space, distinguishing
it from the normal seasonal progression visible in other years.

## 4. Comparison with Conventional Methods

Figure 2 (column 3) and Figure 3 provide direct comparisons between the
velocity anomaly approach and conventional detection methods.

The velocity method offers a fundamentally different detection paradigm.
Rather than asking whether conditions are extreme at individual time
steps, it asks whether the trajectory of the system is anomalous relative
to its expected dynamics. This distinction is most apparent in Figure 3,
which shows the full 10+ year record for the most discriminating case
study. Normal wet season onsets produce SPI exceedances (the conventional
method fires) but do not produce velocity anomalies (the whiplash metric
remains quiet). The actual compound event, however, triggers both
metrics.

The key advantage of the velocity approach is its ability to distinguish
between statistically extreme conditions that are dynamically expected
(normal seasonal transitions) and conditions that represent genuine
trajectory departures (compound events). This property makes it
particularly well-suited for regions with strong seasonality, where
threshold-based methods are prone to seasonal false positives.

There are also important complementarities. The SPI and percentile
methods provide monthly-resolution context about the severity of
individual drought and flood phases. The velocity method adds a layer
of transition detection that these conventional approaches cannot
provide. An operational early warning system would ideally combine both
types of information.

## 5. Implications and Next Steps

These proof-of-concept results establish that attractor velocity
anomalies can detect compound drought-flood events and, critically, can
discriminate them from normal seasonal transitions. The three case
studies span different climate drivers (ENSO, IOD), different regions
(Horn of Africa, southern Africa), and different temporal patterns
(single-season and multi-year), suggesting the method’s generalizability.

The next phase of this dissertation extends this point-based analysis to
full spatial fields. Figure 4 shows the geographic context: the three
MVP event regions within the broader Sub-Saharan African domain. The
regionalization chapter will apply the velocity anomaly framework to
gridded soil moisture data across all of Sub-Saharan Africa, identifying
hotspots where compound events cluster and mapping the spatial coherence
of whiplash trajectories. This requires scaling the EDM embedding and
S-map computation to thousands of grid cells, leveraging the
parameterized figure functions developed here.

The agricultural impact chapter will link whiplash detections to
crop yield anomalies, testing whether the velocity metric predicts
agricultural losses better than conventional indices. The hypothesis is
that trajectory-based detection captures the compounding effect — the
interaction between drought damage and flood damage — that threshold
methods treat as independent events. Finally, the continental scaling
chapter will produce a climatology of compound event frequency and
intensity across Sub-Saharan Africa, providing the first attractor-based
characterization of compound hydroclimatic hazard at continental scale.
