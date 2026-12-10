# Campaign weather lighting and surfaces

The six profiles are authored by `Tools/Campaign/weather_profiles.py` and applied by `BP_SimulationEnvironment` to every campaign map. Each map's two rounds receive distinct random weather selections; continuing a checkpoint restores its saved selection.

## Lighting

The photographic sky and matching image-based ambient/reflection cubes come from the earlier FabAssetLab Saltline lighting study. Four textures retain their `/Game/RelayNine/Skylight` package paths to avoid redirects. The game has no runtime dependency on the donor project.

- Clear sky: Harbor photo, brightest source at azimuth 38 degrees, elevation 7.69 degrees.
- Overcast/rain: City photo, brightest cloud bank at azimuth -22 degrees, elevation 34.673 degrees.
- The directional light points opposite the photographed source direction. Native Make Rotator nodes are used; the earlier textual Pitch/Yaw literal silently evaluated to zero rotation in the Blueprint pin. At night the same source becomes cool moonlight and the visible sky is tinted and dimmed; it is not an unlit black background.
- Overcast and rain retain soft directional light plus stronger ambient illumination. A restrained shadow-gamma adjustment keeps recesses readable.
- Lumen GI and reflections override inherited level settings. Reflection quality is 1.5; final gather quality is 1.25. Local authored lamps remain active.
- Fog is modest and starts beyond the immediate combat area. It is not used to hide missing sky or geometry.

## Surfaces

`build_weather_surfaces.py` produces one shared native material and 178 derived material instances. The environment actor substitutes them on matching static level meshes at runtime. Original material assets, authored maps, weapon materials, and character materials are preserved.

Base color, metallic/roughness textures, normal inputs, emissive textures and factors are retained. Wetness combines a broad world-space drainage field, thinner wet film, upward-facing pooled water, and subtle animated ripple normals. Porous surfaces retain higher roughness than metal and hard paving. Unsupported glass/transparency, foliage, fences and existing water retain their original materials. Clear weather is dry, overcast has a slight film, and rain activates full wetness through `MPC_SurfaceWeather`.

This is a material response and environment reflection system, not a fluid simulation. The prior study's expensive whole-street planar reflection capture is not duplicated across six gameplay maps; these maps use Lumen reflections.

## Rain audio

`RAIN_VOLUME = 0.10`, reduced from the previous 0.20 (half amplitude, approximately -6.02 dB). Both component defaults and runtime `ApplyWeatherProfile` enforce it. The source recording, weapon audio, enemy footsteps and hit feedback are unchanged. Rain audio plays only in the two rain profiles.

## Attribution / provenance

The sky textures reuse normalized HDR derivatives already present in FabAssetLab. Exact provenance and source orientation are in `SourceArt/Weather/Saltline/skies.json`:

- Overcast Soil Pure Sky — Sergej Majboroda, sky edits by Jarod Guest; CC0-1.0; https://polyhaven.com/a/overcast_soil_puresky
- Wasteland Clouds Pure Sky — Sergej Majboroda, sky edits by Jarod Guest; CC0-1.0; https://polyhaven.com/a/wasteland_clouds_puresky

The original local implementation references were `Design/SaltlineLighting.md`, `Tools/RelayNine/skylight.py`, `Tools/RelayNine/city_weather.py`, and `Tools/RelayNine/harbor_materials.py`. Campaign materials adapt those lighting/drainage principles to this project's existing glTF surfaces.
