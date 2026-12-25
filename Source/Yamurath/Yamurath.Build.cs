// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.

using UnrealBuildTool;

public class Yamurath : ModuleRules
{
	public Yamurath(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[] {
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EnhancedInput",
			"AIModule",
			"StateTreeModule",
			"GameplayStateTreeModule",
			"UMG",
			"Slate",
			"SlateCore",
			"RHI", "RenderCore",
			"CascadeRuntime"
		});

		PublicIncludePaths.AddRange(new string[] {
			"Yamurath",
			"Yamurath/Variant_Combat",
			"Yamurath/Variant_Combat/AI",
			"Yamurath/Variant_Combat/Animation",
			"Yamurath/Variant_Combat/Gameplay",
			"Yamurath/Variant_Combat/Interfaces",
			"Yamurath/Variant_Combat/UI"
		});
	}
}
