#pragma once

#include "CoreMinimal.h"
#include "ItemBonus.generated.h"

/** Nahodne vlastnosti nalezenych veci */
UENUM()
enum class EItemBonus : uint8
{
	Attack,
	Critical,
	Vampire,
	Life,
	Defense,
	Animals,
	Orcs,
	Stones,
	Luck
};

USTRUCT()
struct FItemBonus
{
	GENERATED_BODY()

	UPROPERTY(SaveGame)
	EItemBonus Kind = EItemBonus::Attack;

	UPROPERTY(SaveGame)
	float Value = 0.0f;

	/** Radek do popisku, treba "Silnejsi proti skretum +12 %" */
	FString Describe() const;
};

/** Bonusy jedne veci; jejich pocet je zaroven vzacnost */
USTRUCT()
struct FBonusList
{
	GENERATED_BODY()

	static constexpr int32 Most = 3;

	UPROPERTY(SaveGame)
	TArray<FItemBonus> List;

	/** Nahodi Count ruznych bonusu, silnejsich podle levelu veci */
	static FBonusList Roll(int32 Count, int32 ItemLevel, bool bWeapon);

	/** Kolik bonusu bude mit prave nalezena vec. Luck je v procentech */
	static int32 RollCount(float Luck);

	static FLinearColor GetColor(int32 Count);
	static FString GetRarity(int32 Count);
};
