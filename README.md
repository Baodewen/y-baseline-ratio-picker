# Y Baseline Ratio Picker

A small `PyQt5` desktop tool for image-based point picking and normalized vertical measurement.

This project is built for one specific workflow:

1. Pick a first point `P1`
2. Pick a second point `P2` to define a vertical baseline
3. Click any later point `M`
4. Read the signed vertical offset and its ratio against the baseline immediately

It is intentionally narrow, explicit, and reproducible.

![Main UI](1.png)

## What It Computes

The tool uses the following definitions:

- `baseline = y(P1) - y(P2)`
- `dy = y(P1) - y(M)`
- `ratio = dy / baseline`

The coordinate system is the image pixel coordinate system.
In standard image space, `y` increases downward.

The recommended workflow is:

- click the lower point first as `P1`
- click the upper point next as `P2`

If you click in the opposite order, the program still keeps the signed formula instead of silently changing the math.

## Features

- pixel-accurate image display
- fine crosshair cursor on hover
- click-based point marking for `P1`, `P2`, and `M`
- live local magnifier for more accurate picking
- adjustable zoom factor for the magnifier
- real-time coordinate display
- real-time `dy` and `ratio` calculation
- reset baseline
- clear only the current measurement point while keeping the baseline

## Why This Tool Exists

In many practical cases, the real target is not an absolute pixel value.
What matters is:

`how far the current point is from a reference point along the y axis, normalized by a baseline`

Doing this manually on screenshots or figures is error-prone because:

- the click position is hard to control
- local details are hard to inspect
- the ratio has to be computed by hand

This tool packages those steps into one minimal desktop workflow.

## Interface

The UI is split into two parts:

- left: the original image for exact clicking
- right: controls, current coordinates, computed ratio, and a local magnifier

The magnifier is intentionally a helper view only.
It does not change the click coordinate definition on the main image.

## Screenshots

| Preview | Description |
| --- | --- |
| ![Preview 1](1.png) | Main interface |
| ![Preview 2](2.png) | Example image 2 |
| ![Preview 3](3.png) | Example image 3 |
| ![Preview 4](4.png) | Example image 4 |
| ![Preview 5](5.png) | Example image 5 |
| ![Preview 6](6.png) | Example image 6 |

## Project Structure

```text
.
|- air_y_ratio_tool.py
|- requirements.txt
|- README.md
|- 1.png
|- 2.png
|- 3.png
|- 4.png
|- 5.png
`- 6.png
```

## Installation

Create a virtual environment if you want isolation, then install:

```bash
pip install -r requirements.txt
```

Or install the only runtime dependency directly:

```bash
pip install PyQt5
```

## Usage

Run:

```bash
python air_y_ratio_tool.py
```

Suggested interaction order:

1. Open an image, or use one of the sample images in this repository.
2. Move the mouse over the target region and use the crosshair plus the magnifier to inspect the exact pixel.
3. Click `P1`.
4. Click `P2` to define the baseline.
5. Click anywhere else to set `M` and read `dy` and `ratio`.

## Typical Use Cases

- extracting relative height from screenshots
- manual measurement on plots, diagrams, or UI captures
- normalized point reading from static figures
- fast human-in-the-loop visual calibration

## Design Principles

This tool stays simple on purpose:

- no automatic detection
- no hidden coordinate remapping
- no ambiguous formula switching

The priority is:

`human control + explicit math + reproducible behavior`

## Requirements

- Python 3.9+
- PyQt5

## License

No license file is included yet.
If you want to publish this repository publicly, adding an `MIT` license is a reasonable next step.
