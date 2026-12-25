#include "World/MonsterPack.h"
#include "Combat/StatsComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"
#include "World/Monster.h"

AMonsterPack::AMonsterPack()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AMonsterPack::BeginPlay()
{
	Super::BeginPlay();

	// nahodny zacatek rozlozi kontroly smecek do ruznych snimku
	GetWorldTimerManager().SetTimer(Timer, this, &AMonsterPack::Update, 0.25f, true, FMath::FRandRange(0.1f, 0.35f));
}

void AMonsterPack::Enrage() const
{
	for (const TWeakObjectPtr<AMonster>& Member : Alive)
	{
		if (Member.IsValid())
		{
			Member->Enrage();
		}
	}
}

void AMonsterPack::Update()
{
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!Player)
	{
		return;
	}

	Alive.RemoveAll([](const TWeakObjectPtr<AMonster>& Member) { return !Member.IsValid() || Member->GetStats()->IsDead(); });

	const double Now = GetWorld()->GetTimeSeconds();
	const float Distance = FVector::Dist2D(Player->GetActorLocation(), GetActorLocation());

	if (Distance > SleepDistance && Spawned > 0)
	{
		for (const TWeakObjectPtr<AMonster>& Member : Alive)
		{
			Member->Destroy();
		}
		Alive.Reset();
		Spawned = 0;
	}
	else if (Spawned >= Count && Alive.IsEmpty())
	{
		Spawned = 0;
		ReadyTime = Now + RespawnDelay;
	}
	else if (Spawned < Count && Distance < WakeDistance && Now >= ReadyTime)
	{
		// po jednom, aby cela smecka nevznikla v jednom snimku a hra necukla
		const FVector Place = GetActorLocation() + FVector(FMath::RandPointInCircle(Radius), 0.0f);
		if (AMonster* Member = AMonster::Spawn(GetWorld(), Monster, Level, Place, false))
		{
			Member->SetOwner(this);
			Alive.Add(Member);
		}
		++Spawned;
	}
}