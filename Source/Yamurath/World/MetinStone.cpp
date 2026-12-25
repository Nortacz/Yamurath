#include "World/MetinStone.h"
#include "Combat/Language.h"
#include "Combat/MetinHUD.h"
#include "Combat/StatsComponent.h"
#include "CombatGameMode.h"
#include "CombatPlayerController.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "TimerManager.h"
#include "World/FlashEffect.h"
#include "World/LootPickup.h"
#include "World/Monster.h"

AMetinStone::AMetinStone()
{
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetCollisionProfileName(FName("BlockAllDynamic"));
	Mesh->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	RootComponent = Mesh;

	Stats = CreateDefaultSubobject<UStatsComponent>(TEXT("Stats"));
}

void AMetinStone::BeginPlay()
{
	Super::BeginPlay();
	Restore();
}

void AMetinStone::Restore()
{
	Stats->DisplayName = StoneName;
	Stats->Level = Level;
	Stats->MaxHP = FMath::RoundToFloat(BaseHP * (1.0f + 0.35f * (Level - 1)));
	Stats->Defense = 0.8f * (Level - 1);
	Stats->Refill();

	WavesSpawned = 0;
	SetActorHiddenInGame(false);
	SetActorEnableCollision(true);
}

void AMetinStone::ApplyDamage(float Damage, AActor* DamageCauser, const FVector& DamageLocation, const FVector& DamageImpulse)
{
	if (Stats->TakeHit(Damage, DamageLocation) <= 0.0f)
	{
		return;
	}

	// silny uder muze preskocit vic hranic najednou, zadna vlna se ale neztrati
	const float LostPercent = 100.0f * (1.0f - Stats->GetHPPercent());
	while (WavesSpawned < FMath::FloorToInt(LostPercent / WavePercent) && (WavesSpawned + 1) * WavePercent < 100.0f)
	{
		SpawnWave();
	}

	if (Stats->IsDead())
	{
		HandleDeath();
	}
}

void AMetinStone::SpawnWave()
{
	if (WaveMonsters.IsEmpty())
	{
		++WavesSpawned;
		return;
	}

	ACombatGameMode::PlaySfx(this, FName("Vlna"));

	const FName Row = WaveMonsters[WavesSpawned % WaveMonsters.Num()];
	++WavesSpawned;

	const float Turn = FMath::FRandRange(0.0f, 360.0f);
	for (int32 Index = 0; Index < WaveSize; ++Index)
	{
		const FVector Offset = FRotator(0.0f, Turn + 360.0f * Index / WaveSize, 0.0f).RotateVector(FVector(420.0f, 0.0f, 0.0f));
		AMonster::Spawn(GetWorld(), Row, Level, GetActorLocation() + Offset, true);
	}

	if (const ACombatGameMode* Mode = GetWorld()->GetAuthGameMode<ACombatGameMode>())
	{
		AFlashEffect::Spawn(GetWorld(), Mode->RingMesh, GetActorLocation() + FVector(0, 0, 25), FLinearColor(0.9f, 0.1f, 0.15f), FVector(1.0f), FVector(5.0f), 0.7f);
		AFlashEffect::SpawnLight(this, FLinearColor(1.0f, 0.08f, 0.1f), 80.0f, 1300.0f, 0.9f, false);
		AFlashEffect::SpawnSeal(this, "Znak4", FLinearColor(1.0f, 0.06f, 0.1f), 520.0f, 1.6f, false);
	}
}

void AMetinStone::HandleDeath()
{
	if (ACombatPlayerController* PC = Cast<ACombatPlayerController>(GetWorld()->GetFirstPlayerController()))
	{
		PC->GainXP(XP);
		PC->QuestEvent(EQuestKind::Stone, FName(StoneName.ToString()));
	}
	AMetinHUD::ShowMessage(this, Tr(TEXT("{0} zničen!"), { Tr(StoneName) }), FLinearColor(1.0f, 0.55f, 0.2f));

	ACombatGameMode::PlaySfx(this, FName("Kamen"));

	// odmena se rozdeli na vic hromadek, aby bylo co sbirat
	for (int32 Index = 0; Index < 4; ++Index)
	{
		ALootPickup::Drop(GetWorld(), ELootType::Yang, FMath::RoundToInt(Yang * FMath::FRandRange(0.2f, 0.3f)), NAME_None, GetActorLocation());
	}
	ALootPickup::Drop(GetWorld(), ELootType::HealthPotion, 2, NAME_None, GetActorLocation());
	ALootPickup::Drop(GetWorld(), ELootType::ManaPotion, 2, NAME_None, GetActorLocation());
	if (!WeaponDrop.IsNone() && FMath::FRand() < WeaponDropChance)
	{
		// z kamene pada vzdycky aspon kouzelny mec
		ALootPickup::Drop(GetWorld(), ELootType::Weapon, 1, WeaponDrop, GetActorLocation(), FMath::Max(1, FBonusList::RollCount(100.0f)));
	}
	if (FMath::FRand() < 0.7f)
	{
		ALootPickup::DropArmor(GetWorld(), Level + 1, GetActorLocation());
	}

	if (const ACombatGameMode* Mode = GetWorld()->GetAuthGameMode<ACombatGameMode>())
	{
		AFlashEffect::Spawn(GetWorld(), Mode->BeamMesh, GetActorLocation(), FLinearColor(1.0f, 0.35f, 0.1f), FVector(2.0f, 2.0f, 1.0f), FVector(0.2f, 0.2f, 4.0f), 1.2f);
		ACombatGameMode::PlayFx(this, "Kamen", FVector(0.0, 0.0, 60.0), 1.5f);
		AFlashEffect::SpawnLight(this, FLinearColor(1.0f, 0.25f, 0.08f), 160.0f, 2000.0f, 1.6f, false);
	}

	SetActorHiddenInGame(true);
	SetActorEnableCollision(false);
	GetWorldTimerManager().SetTimer(RespawnTimer, this, &AMetinStone::Restore, RespawnDelay);
}