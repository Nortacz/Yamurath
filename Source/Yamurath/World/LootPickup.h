#pragma once

#include "CoreMinimal.h"
#include "Combat/ItemBonus.h"
#include "GameFramework/Actor.h"
#include "LootPickup.generated.h"

class UStaticMeshComponent;

UENUM(BlueprintType)
enum class ELootType : uint8
{
	Yang,
	HealthPotion,
	ManaPotion,
	Weapon,
	Armor
};

/** Predmet na zemi, sbira se klavesou Z nebo E. */
UCLASS()
class ALootPickup : public AActor
{
	GENERATED_BODY()

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UStaticMeshComponent> Mesh;

public:

	ALootPickup();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Loot")
	ELootType Type = ELootType::Yang;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Loot")
	int32 Amount = 1;

	/** Radek z DT_Weapons nebo DT_Armor */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Loot")
	FName Item;

	/** Nahodne vlastnosti meče nebo zbroje */
	UPROPERTY()
	FBonusList Bonuses;

	/** Text nad predmetem */
	FString Label;

	/** BonusCount = vzacnost mece nebo zbroje, 0 az 3 */
	static void Drop(UWorld* World, ELootType Type, int32 Amount, FName Item, const FVector& Near, int32 BonusCount = 0);

	/** Nahodny kus zbroje, ktery patri k levelu monstra */
	static void DropArmor(UWorld* World, int32 Level, const FVector& Near);

	/** Nahodna odmena z monstra */
	static void DropFrom(const AActor* Monster, int32 Yang, FName Weapon, float WeaponChance, int32 Level, float ArmorChance);
};