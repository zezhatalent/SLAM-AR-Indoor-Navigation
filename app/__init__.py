"""SLAM-AR Indoor Navigation Assistant - simulation backend package.

Project 15: SLAM-Based AR Indoor Navigation Assistant for the Visually Impaired.
This package implements a web-based simulation of the core algorithms:

    Module 1  indoor_map       - synthetic college floor plan (grid graph)
    Module 2  localization     - simulated SLAM position / heading tracking
    Module 3  hazard_detector  - hazard zone detection and alerts
    Module 4  path_planner     - A* pathfinding on the grid
    Module 5  voice_guide      - turn-by-turn voice guidance + command parsing
    Module 6  field_test       - automated field-testing / accuracy metrics
    main      - FastAPI HTTP server exposing everything to the React UI
"""
