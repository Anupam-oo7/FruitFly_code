# HouseFly_code

A virtual fruit-fly navigation project, starting with a small, reproducible 2D environment.

## Current scope

This version is a rule-based navigation baseline, **not a simulated biological brain**. The intended biological reference for future work is the fruit fly (Drosophila), not the housefly. No connectome dataset is included or loaded.

The agent seeks green food targets and avoids circular obstacles and arena walls using three distance sensors. It currently knows the food bearing directly; this is an engineering simplification, not modeled fly vision or smell. Food respawns after collection. The controller can get stuck in some configurations and is not a general path planner.

## Run

Use Python 3.10 or newer with Tk support. No pip packages are required.

```sh
git clone https://github.com/Anupam-oo7/HouseFly_code.git
cd HouseFly_code
python fly_navigation.py
```

On Windows, `py fly_navigation.py` also works if the Python launcher is installed. On Linux, Tk may need to be installed separately through your OS package manager. A desktop display is needed for the window.

- Space: pause or resume.
- R: reset the same seeded world.
- White arrow: agent; green dot: food; dashed rays: distance sensors.
- Blocked steps: attempted movements rejected by collision handling, not distinct collision events.

## Headless verification

```sh
python fly_navigation.py --headless --seed 7 --steps 12000
python fly_navigation.py --headless --seed 42 --steps 12000
```

Every step asserts that the fly remains outside obstacles and inside the arena. These two runs collected 32 and 8 food targets respectively, with zero blocked steps. They are smoke tests, not evidence of biological accuracy or general navigation success. GUI rendering has not been visually tested in the development environment.

The simulation advances at a fixed 1/60-second timestep; wall-clock playback depends on rendering speed.

## Next milestones

1. Separate environment, sensory observations, and controller into modules.
2. Add an explicit spiking-neuron controller and compare it with this baseline across seeds.
3. Select and document a real fruit-fly circuit dataset, its license, and the sensory/motor mapping.
4. Add connectome-based experiments and neuron ablations, with clear separation between biological data and modeling assumptions.
