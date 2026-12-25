// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "CombatGameMode.generated.h"

class UDataTable;
class UMaterialInterface;
class UStaticMesh;
class UTexture2D;
class UParticleSystem;
class UParticleSystemComponent;

/**
 *  Simple GameMode for a third person combat game
 */
UCLASS(abstract)
class ACombatGameMode : public AGameModeBase
{
	GENERATED_BODY()
	
public:

	/** Constructor */
	ACombatGameMode();

	/** Tabulka monster, radky jsou FMonsterRow */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Yamurath", meta=(RequiredAssetDataTags="RowStructure=/Script/Yamurath.MonsterRow"))
	TObjectPtr<UDataTable> MonsterTable;

	/** Tabulka ukolu, radky jsou FQuestRow */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Yamurath", meta=(RequiredAssetDataTags="RowStructure=/Script/Yamurath.QuestRow"))
	TObjectPtr<UDataTable> QuestTable;

	/** Namluvene dialogy, viz FVoiceRow */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Yamurath|Sound")
	TObjectPtr<UDataTable> VoiceTable;

	/** Svitici material efektu s parametry Color a Opacity */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Yamurath|Effects")
	TObjectPtr<UMaterialInterface> GlowMaterial;

	/** Kruh na zemi o polomeru 100 cm */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Yamurath|Effects")
	TObjectPtr<UStaticMesh> RingMesh;

	/** Sloup svetla o polomeru 100 cm */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Yamurath|Effects")
	TObjectPtr<UStaticMesh> BeamMesh;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Yamurath|Loot")
	TObjectPtr<UStaticMesh> YangMesh;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Yamurath|Loot")
	TObjectPtr<UStaticMesh> HealthPotionMesh;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Yamurath|Loot")
	TObjectPtr<UStaticMesh> ManaPotionMesh;

	/** Nazev hry na uvodni obrazovku */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Yamurath")
	TObjectPtr<UTexture2D> Logo;

	/** Obrazky lektvaru do inventare */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Yamurath|Loot")
	TObjectPtr<UTexture2D> HealthPotionIcon;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Yamurath|Loot")
	TObjectPtr<UTexture2D> ManaPotionIcon;

	/** Zbroj, helma, stit i boty na zemi */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Yamurath|Loot")
	TObjectPtr<UStaticMesh> ArmorMesh;

	/** Zvuky podle udalosti, vyrabi je Tools/make_sounds.py. Hudba a Okoli hraji porad dokola */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Yamurath|Sound")
	TMap<FName, TObjectPtr<USoundBase>> Sounds;

	/** Zahraje zvuk v miste Source, pokazde trochu jinou vyskou */
	static void PlaySfx(const AActor* Source, FName Name, float Volume = 1.0f, float Pitch = 1.0f);

	/** 0 ticho, 1 potichu, 2 naplno. Ulozi se pro pristi spusteni. */
	/** Pictures of the bottom panel, the map and the skills, drawn by Tools/make_ui.py and make_map.py */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Yamurath|HUD")
	TMap<FName, TObjectPtr<UTexture2D>> Art;

	/** Living parts of the HUD: vessels, cooldowns and the round map, made by Tools/make_hud.py */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Yamurath|HUD")
	TMap<FName, TObjectPtr<UMaterialInterface>> UIMaterials;

	/** Particles of the skills and of a new level */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Yamurath|Effects")
	TMap<FName, TObjectPtr<UParticleSystem>> Particles;

	static UTexture2D* FindArt(const UObject* Context, FName Name);
	static UMaterialInterface* FindUIMaterial(const UObject* Context, FName Name);

	/** Plays particles at the actor, or lets them follow it */
	static UParticleSystemComponent* PlayFx(AActor* Source, FName Name, const FVector& Offset = FVector::ZeroVector, float Scale = 1.0f, bool bFollow = false);

	static int32 GetSoundLevel();
	static void SetSoundLevel(int32 SoundLevel);

protected:

	/** Initialization */
	virtual void BeginPlay() override;

	/** Assigns a PlayerStart to a specific player */
	virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;

protected:

	/** Determines how many local players should be spawned on game start */
	UPROPERTY(EditDefaultsOnly, Category="Local Multiplayer", meta = (ClampMin = 1, ClampMax = 4))
	int32 NumberOfLocalPlayers = 1;

	/** Used to assign players to different PlayerStarts in the level */
	int32 CurrentPlayerStartAssignment = 0;
};
