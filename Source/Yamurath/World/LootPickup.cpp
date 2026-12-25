#include "World/LootPickup.h"
#include "Combat/Language.h"
#include "Combat/ArmorRow.h"
#include "Combat/WeaponRow.h"
#include "CombatGameMode.h"
#include "CombatPlayerController.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "World/Monster.h"

ALootPickup::ALootPickup()
{
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);
	RootComponent = Mesh;

	// nesebrane veci zmizi, aby se jich na mape nehromadily stovky
	InitialLifeSpan = 90.0f;
}

void ALootPickup::Drop(UWorld* World, ELootType Type, int32 Amount, FName Item, const FVector& Near, int32 BonusCount)
{
	const ACombatGameMode* Mode = World->GetAuthGameMode<ACombatGameMode>();
	const ACombatPlayerController* PC = Cast<ACombatPlayerController>(World->GetFirstPlayerController());

	if (!Mode || !PC || Amount <= 0)
	{
		return;
	}

	const FVector Place = AMonster::FindGround(World, Near + FVector(FMath::RandPointInCircle(170.0f), 0.0f));
	ALootPickup* Loot = World->SpawnActor<ALootPickup>(Place, FRotator(0.0f, FMath::FRandRange(0.0f, 360.0f), 0.0f));

	Loot->Type = Type;
	Loot->Amount = Amount;
	Loot->Item = Item;

	switch (Type)
	{
	case ELootType::Yang:
		Loot->Mesh->SetStaticMesh(Mode->YangMesh);
		Loot->Label = FString::Printf(TEXT("%d Yang"), Amount);
		break;
	case ELootType::HealthPotion:
		Loot->Mesh->SetStaticMesh(Mode->HealthPotionMesh);
		Loot->Label = Tr(TEXT("Červený lektvar"));
		break;
	case ELootType::ManaPotion:
		Loot->Mesh->SetStaticMesh(Mode->ManaPotionMesh);
		Loot->Label = Tr(TEXT("Modrý lektvar"));
		break;
	case ELootType::Weapon:
		if (const FWeaponRow* Row = PC->GetWeaponTable()->FindRow<FWeaponRow>(Item, TEXT("Loot")))
		{
			// mec lezi na zemi
			Loot->Mesh->SetStaticMesh(Row->Mesh);
			Loot->SetActorRotation(FRotator(90.0f, FMath::FRandRange(0.0f, 360.0f), 0.0f));
			Loot->AddActorWorldOffset(FVector(0.0f, 0.0f, 12.0f));
			Loot->Label = Tr(Row->DisplayName);
		}
		break;
	case ELootType::Armor:
		Loot->Mesh->SetStaticMesh(Mode->ArmorMesh);
		Loot->Label = PC->GetItemName(Item);
		break;
	}

	if (BonusCount > 0 && Type >= ELootType::Weapon)
	{
		Loot->Bonuses = FBonusList::Roll(BonusCount, PC->GetItemLevel(Item), Type == ELootType::Weapon);
		Loot->Label += FString::Printf(TEXT("  (%s)"), *FBonusList::GetRarity(BonusCount));
	}
	if (BonusCount > 1)
	{
		// vzacna vec zari, aby se v trave neztratila, a zustane lezet dyl
		UPointLightComponent* Light = NewObject<UPointLightComponent>(Loot);
		Light->SetupAttachment(Loot->Mesh);
		Light->SetUsingAbsoluteRotation(true);
		Light->SetCastShadows(false);
		Light->SetLightColor(FBonusList::GetColor(BonusCount));
		Light->SetIntensity(BonusCount > 2 ? 9000.0f : 5000.0f);
		Light->SetAttenuationRadius(320.0f);
		Light->RegisterComponent();
		Light->SetWorldLocation(Place + FVector(0.0f, 0.0f, 60.0f));
		Loot->SetLifeSpan(300.0f);
		ACombatGameMode::PlaySfx(Loot, FName("Level"), BonusCount > 2 ? 0.7f : 0.4f, 1.5f);
	}
}

void ALootPickup::DropArmor(UWorld* World, int32 Level, const FVector& Near)
{
	const ACombatPlayerController* PC = Cast<ACombatPlayerController>(World->GetFirstPlayerController());
	TArray<FName> Fitting;

	if (PC && PC->GetArmorTable())
	{
		PC->GetArmorTable()->ForeachRow<FArmorRow>(TEXT("Loot"), [&Fitting, Level](const FName& RowName, const FArmorRow& Row)
		{
			if (Row.Level <= Level + 1 && Row.Level >= Level - 5)
			{
				Fitting.Add(RowName);
			}
		});
	}
	if (!Fitting.IsEmpty())
	{
		Drop(World, ELootType::Armor, 1, Fitting[FMath::RandHelper(Fitting.Num())], Near, FBonusList::RollCount(PC->GetBonus(EItemBonus::Luck)));
	}
}

void ALootPickup::DropFrom(const AActor* Monster, int32 Yang, FName Weapon, float WeaponChance, int32 Level, float ArmorChance)
{
	UWorld* World = Monster->GetWorld();
	const FVector Place = Monster->GetActorLocation();
	const ACombatPlayerController* PC = Cast<ACombatPlayerController>(World->GetFirstPlayerController());
	const float Luck = PC ? PC->GetBonus(EItemBonus::Luck) : 0.0f;
	WeaponChance *= 1.0f + Luck * 0.01f;
	ArmorChance *= 1.0f + Luck * 0.01f;

	if (FMath::FRand() < 0.75f)
	{
		Drop(World, ELootType::Yang, FMath::Max(1, FMath::RoundToInt(Yang * FMath::FRandRange(0.7f, 1.3f))), NAME_None, Place);
	}
	if (FMath::FRand() < 0.18f)
	{
		Drop(World, ELootType::HealthPotion, 1, NAME_None, Place);
	}
	if (FMath::FRand() < 0.12f)
	{
		Drop(World, ELootType::ManaPotion, 1, NAME_None, Place);
	}
	if (!Weapon.IsNone() && FMath::FRand() < WeaponChance)
	{
		Drop(World, ELootType::Weapon, 1, Weapon, Place, FBonusList::RollCount(Luck));
	}
	if (FMath::FRand() < ArmorChance)
	{
		DropArmor(World, Level, Place);
	}
}