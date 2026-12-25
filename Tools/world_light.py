"""Slunce, nebe, opar a barvy otevrene mapy. Vola ho make_world.py; samostatne spusteny prestavi jen svetla v hotove mape, je to otazka minuty."""
import unreal

KINDS = (unreal.DirectionalLight, unreal.SkyAtmosphere, unreal.SkyLight, unreal.WindDirectionalSource, unreal.ExponentialHeightFog, unreal.PostProcessVolume)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def put(cls, z=0.0, rotation=(0, 0, 0)):
    return eas.spawn_actor_from_class(cls, unreal.Vector(0, 0, z), unreal.Rotator(*rotation))


def fit(thing, **values):
    for k, v in values.items():
        thing.set_editor_property(k, v)


def lights():
    # slunce stoji na jihozapade: sviti na pruceli hradu, svatyne i kovarny a stiny bran a stromu lezi pres cestu.
    # Je mnohem silnejsi nez nebe, jinak stiny splynou se svetlem a obraz je plochy
    sun = put(unreal.DirectionalLight, 5000, (0, -31, 36)).light_component
    sun.set_mobility(unreal.ComponentMobility.MOVABLE)
    fit(sun, intensity=17.0, light_color=unreal.Color(r=255, g=218, b=172, a=255), dynamic_shadow_distance_movable_light=6000.0, use_ray_traced_distance_field_shadows=True, distance_field_shadow_distance=50000.0,
        dynamic_shadow_cascades=3, atmosphere_sun_light=True, contact_shadow_length=0.035, light_source_angle=0.7, enable_light_shaft_bloom=True, bloom_scale=0.05, bloom_threshold=0.0, volumetric_scattering_intensity=0.7,
        bloom_tint=unreal.Color(r=255, g=220, b=170, a=255))
    sun.set_light_function_material(unreal.load_asset("/Game/Metin/Nature/M_StinMraku"))
    sun.set_light_function_fade_distance(90000.0)
    sun.set_light_function_disabled_brightness(0.85)
    # jas nebe jde za sluncem, proto cislo mensi nez driv
    fit(put(unreal.SkyAtmosphere).get_component_by_class(unreal.SkyAtmosphereComponent), sky_luminance_factor=unreal.LinearColor(1.6, 1.6, 1.6, 1.0))
    sky = put(unreal.SkyLight, 3000).light_component
    sky.set_mobility(unreal.ComponentMobility.MOVABLE)
    fit(sky, real_time_capture=False, lower_hemisphere_is_black=False, intensity=0.8, cast_shadows=False)
    # bez zdroje vetru stromy ze SpeedTree stoji; silnejsi vitr s nimi skubal o metry
    fit(put(unreal.WindDirectionalSource, 3000, (0, 0, 35)).get_component_by_class(unreal.WindDirectionalSourceComponent), speed=0.3, strength=0.16, min_gust_amount=0.05, max_gust_amount=0.14)
    # opar zakryje misto, kde stromy konci; paprsky slunce mezi stromy pocita jen Ultra, viz DefaultScalability.ini. Obloha je koule 4,5 km daleko, tam uz opar nesmi
    fit(put(unreal.ExponentialHeightFog, -500).component, fog_density=0.014, fog_height_falloff=0.08, start_distance=2500.0, enable_volumetric_fog=True, volumetric_fog_distance=9000.0, volumetric_fog_scattering_distribution=0.45,
        volumetric_fog_extinction_scale=0.5, fog_cutoff_distance=435000.0)
    post = put(unreal.PostProcessVolume)
    post.set_editor_property("unbound", True)
    pp = post.get_editor_property("settings")
    for k, v in dict(auto_exposure_min_brightness=1.0, auto_exposure_max_brightness=1.0, auto_exposure_bias=1.0, bloom_intensity=0.8,
                     # stiny v koutech a pod strechami, odlesky ve vode a na laku; Nizka kvalita oboji sama vypne
                     ambient_occlusion_intensity=0.85, ambient_occlusion_radius=120.0, reflection_method=unreal.ReflectionMethod.LUMEN, screen_space_reflection_intensity=100.0,
                     screen_space_reflection_quality=50.0, screen_space_reflection_max_roughness=0.6, vignette_intensity=0.35,
                     # svetlo odrazene od zeme a sten; kolik ho ktera kvalita pocita, urcuje DefaultScalability.ini
                     dynamic_global_illumination_method=unreal.DynamicGlobalIlluminationMethod.LUMEN,
                     # teplejsi svetla, chladnejsi stiny a vetsi kontrast; jen jina tabulka barev, nic to nestoji
                     color_saturation=unreal.Vector4(1, 1, 1, 1.02), color_contrast=unreal.Vector4(1, 1, 1, 1.14), color_gain_highlights=unreal.Vector4(1.05, 1.0, 0.92, 1), color_gain_shadows=unreal.Vector4(0.90, 0.98, 1.12, 1)).items():
        pp.set_editor_property("override_" + k, True)
        pp.set_editor_property(k, v)
    post.set_editor_property("settings", pp)


if __name__ == "__main__":
    unreal.EditorLoadingAndSavingUtils.load_map("/Game/Metin/Maps/Lvl_World")
    for a in eas.get_all_level_actors():
        if isinstance(a, KINDS):
            eas.destroy_actor(a)
    lights()
    unreal.log(f"MAKE svetla prestavena, ulozeno {unreal.EditorLoadingAndSavingUtils.save_current_level()}")
