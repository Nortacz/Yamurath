#include "World/Monster.h"
#include "World/MonsterPack.h"
#include "Animation/AnimSequence.h"
#include "Combat/StatsComponent.h"
#include "CombatGameMode.h"
#include "CombatPlayerController.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "World/LootPickup.h"

static constexpr float AggroRadius = 900.0f;
static constexpr float LeashRadius = 3500.0f;
static constexpr float CorpseTime = 3.0f;

AMonster::AMonster()
{
	PrimaryActorTick.bCanEverTick = true;

	// zadny AI kontroler ani navigace, pohyb ridi Think()
	AutoPossessAI = EAutoPossessAI::Disabled;
	AIControllerClass = nullptr;
	bUseControllerRotationYaw = false;

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->bRunPhysicsWithNoController = true;
	Movement->bOrientRotationToMovement = true;
	Movement->RotationRate = FRotator(0.0f, 540.0f, 0.0f);
	Movement->bUseRVOAvoidance = false;

	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);

	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetMesh()->bEnableUpdateRateOptimizations = true;
	GetMesh()->SetReceivesDecals(false);
	// Unreal 5.9 spadne, kdyz vlajici latka tesne po zrozeni prejde na hrubsi model (GPUSkinVertexFactory.cpp, bPrevious)
	GetMesh()->bDisableClothSimulation = true;
	GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;

	Stats = CreateDefaultSubobject<UStatsComponent>(TEXT("Stats"));
}

FVector AMonster::FindGround(const UWorld* World, const FVector& Location)
{
	TArray<FHitResult> Hits;
	World->LineTraceMultiByObjectType(Hits, Location + FVector(0, 0, 6000), Location - FVector(0, 0, 6000), FCollisionObjectQueryParams(ECC_WorldStatic));
	return Hits.IsEmpty() ? Location : FVector(Hits.Last().ImpactPoint);
}

AMonster* AMonster::Spawn(UWorld* World, FName RowName, int32 Level, const FVector& Near, bool bAngry)
{
	const ACombatGameMode* Mode = World->GetAuthGameMode<ACombatGameMode>();
	const FMonsterRow* Found = Mode && Mode->MonsterTable ? Mode->MonsterTable->FindRow<FMonsterRow>(RowName, TEXT("Monster")) : nullptr;

	if (!Found)
	{
		return nullptr;
	}

	const FVector Location = FindGround(World, Near) + FVector(0.0f, 0.0f, Found->HalfHeight * Found->Scale + 5.0f);
	const FTransform Transform(FRotator(0.0f, FMath::FRandRange(0.0f, 360.0f), 0.0f), Location, FVector(Found->Scale));

	AMonster* Monster = World->SpawnActorDeferred<AMonster>(StaticClass(), Transform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
	Monster->Row = *Found;
	Monster->Kind = RowName;
	Monster->bAngry = bAngry;
	// ne InitCapsuleSize: telo uz existuje a zustalo by vysoke jako clovek, velka zvirata by se vznasela a klouzala pozpatku
	Monster->GetCapsuleComponent()->SetCapsuleSize(FMath::Min(40.0f, Found->HalfHeight), Found->HalfHeight, false);
	Monster->GetCharacterMovement()->MaxWalkSpeed = Found->Speed;

	const float Growth = static_cast<float>(FMath::Max(Level, 1) - 1);
	Monster->Stats->DisplayName = Found->DisplayName;
	Monster->Stats->Level = FMath::Max(Level, 1);
	Monster->Stats->MaxHP = FMath::RoundToFloat(Found->HP * (1.0f + 0.25f * Growth));
	Monster->Stats->Attack = Found->Attack * (1.0f + 0.12f * Growth);
	Monster->Stats->Defense = Found->Defense + 0.8f * Growth;
	Monster->Stats->Refill();

	Monster->FinishSpawning(Transform);
	return Monster;
}

void AMonster::BeginPlay()
{
	Super::BeginPlay();

	Home = GetActorLocation();
	WanderTarget = Home;

	if (Row.SkeletalMesh)
	{
		GetMesh()->SetRelativeTransform(FTransform(FRotator(0.0f, Row.MeshYaw, 0.0f), FVector(0.0f, 0.0f, -Row.HalfHeight), FVector(Row.MeshScale)));
		GetMesh()->SetSkeletalMesh(Row.SkeletalMesh);

		// nejpodrobnejsi stupen hrdinu z balicku je pro postavu pres celou obrazovku, ve smecce by jen brzdil
		if (Row.SkeletalMesh->GetLODNum() > 3)
		{
			GetMesh()->OverrideMinLOD(1);
		}
		Anim = UMetinAnim::Setup(GetMesh(), Row.Moves);

		if (Row.Material)
		{
			for (int32 Index = 0; Index < GetMesh()->GetNumMaterials(); ++Index)
			{
				GetMesh()->SetMaterial(Index, Row.Material);
			}
		}
	}
}

void AMonster::Stun(float Seconds)
{
	StunLeft = FMath::Max(StunLeft, Seconds);
	WindupLeft = 0.0f;
}

void AMonster::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (!Stats->IsDead())
	{
		Think(DeltaSeconds);
	}
}

void AMonster::Think(float DeltaSeconds)
{
	CooldownLeft -= DeltaSeconds;

	if (StunLeft > 0.0f)
	{
		StunLeft -= DeltaSeconds;
		return;
	}

	APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	const UStatsComponent* PlayerStats = Player ? Player->FindComponentByClass<UStatsComponent>() : nullptr;
	const bool bPlayerAlive = PlayerStats && !PlayerStats->IsDead();
	const float Distance = bPlayerAlive ? FVector::Dist(Player->GetActorLocation(), GetActorLocation()) : TNumericLimits<float>::Max();

	if (bAngry && (!bPlayerAlive || FVector::Dist2D(Home, GetActorLocation()) > LeashRadius))
	{
		// vzdat se, vratit se domu a uzdravit se
		bAngry = false;
		WindupLeft = 0.0f;
		WanderTarget = Home;
		NextWander = 8.0f;
		Stats->Refill();
	}
	else if (!bAngry && Distance < AggroRadius && FVector::Dist2D(Home, GetActorLocation()) < LeashRadius * 0.5f)
	{
		bAngry = true;
	}

	if (!bAngry)
	{
		NextWander -= DeltaSeconds;
		if (NextWander <= 0.0f)
		{
			NextWander = FMath::FRandRange(3.0f, 7.0f);
			WanderTarget = Home + FVector(FMath::RandPointInCircle(350.0f), 0.0f);
		}
		if (FVector::Dist2D(WanderTarget, GetActorLocation()) > 60.0f)
		{
			// doma se jen prochazi, z dalky se vraci behem
			const float Stroll = Row.Moves.Walk ? Row.Moves.WalkSpeed * Row.Scale * 1.5f / Row.Speed : 0.4f;
			Walk(WanderTarget, FVector::Dist2D(Home, GetActorLocation()) > 600.0f ? 1.0f : Stroll);
		}
		return;
	}

	if (WindupLeft > 0.0f)
	{
		WindupLeft -= DeltaSeconds;
		if (WindupLeft <= 0.0f)
		{
			Strike(Player);
		}
		return;
	}

	const float Reach = Row.AttackRange * FMath::Max(1.0f, Row.Scale);
	if (Distance > Reach * 0.9f)
	{
		Walk(Player->GetActorLocation(), 1.0f);
		return;
	}

	const FRotator Facing(0.0f, (Player->GetActorLocation() - GetActorLocation()).Rotation().Yaw, 0.0f);
	SetActorRotation(FMath::RInterpTo(GetActorRotation(), Facing, DeltaSeconds, 10.0f));

	if (CooldownLeft <= 0.0f)
	{
		CooldownLeft = Row.AttackCooldown * FMath::FRandRange(0.85f, 1.25f);
		WindupLeft = Row.WindupTime;
		if (Anim && !Row.Attacks.IsEmpty())
		{
			Anim->PlayAction(Row.Attacks[FMath::RandHelper(Row.Attacks.Num())]);
		}
	}
}

void AMonster::Walk(const FVector& Target, float SpeedScale)
{
	const FVector Direction = (Target - GetActorLocation()).GetSafeNormal2D();

	// strom, kamen nebo dum v ceste obejde tou stranou, kde je volno, a drzi se ji, aby nekmitalo sem a tam
	// shortcut: vidi jen par metru dopredu, ze slepe ulicky ven netrefi; pro bludiste by to chtelo navigacni sit
	if (GetWorld()->GetTimeSeconds() >= NextLook)
	{
		NextLook = GetWorld()->GetTimeSeconds() + FMath::FRandRange(0.15f, 0.25f);
		const float Distance = FMath::Min(260.0f, static_cast<float>(FVector::Dist2D(Target, GetActorLocation())));

		if (IsPathClear(Direction, Distance))
		{
			DetourAngle = 0.0f;
		}
		else
		{
			for (const float Angle : { 40.0f, 75.0f, 110.0f, -40.0f, -75.0f, -110.0f })
			{
				if (IsPathClear(Direction.RotateAngleAxis(Angle * DetourSide, FVector::UpVector), Distance))
				{
					DetourAngle = Angle * DetourSide;
					DetourSide = FMath::Sign(DetourAngle);
					break;
				}
			}
		}
	}

	AddMovementInput(Direction.RotateAngleAxis(DetourAngle, FVector::UpVector), SpeedScale);
}

bool AMonster::IsPathClear(const FVector& Direction, float Distance) const
{
	FHitResult Hit;
	const FCollisionShape Shape = FCollisionShape::MakeSphere(GetCapsuleComponent()->GetScaledCapsuleRadius() * 0.8f);
	// vsechno, co zastavi postavu (i kamen Yamur), jen ostatni postavy ne
	FCollisionResponseParams Response(ECR_Block);
	Response.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
	return !GetWorld()->SweepSingleByChannel(Hit, GetActorLocation(), GetActorLocation() + Direction * Distance, FQuat::Identity, ECC_Pawn, Shape, FCollisionQueryParams(SCENE_QUERY_STAT(MonsterPath), false, this), Response)
		|| GetCharacterMovement()->IsWalkable(Hit);
}

void AMonster::Strike(APawn* Player)
{
	const float Reach = Row.AttackRange * FMath::Max(1.0f, Row.Scale) * 1.25f;
	ICombatDamageable* Victim = Cast<ICombatDamageable>(Player);

	if (Victim && FVector::Dist(Player->GetActorLocation(), GetActorLocation()) < Reach)
	{
		Victim->ApplyDamage(Stats->Attack * FMath::FRandRange(0.85f, 1.15f), this, Player->GetActorLocation(), FVector::ZeroVector);
	}
}

void AMonster::ApplyDamage(float Damage, AActor* DamageCauser, const FVector& DamageLocation, const FVector& DamageImpulse)
{
	if (Stats->TakeHit(Damage, GetActorLocation()) <= 0.0f)
	{
		return;
	}

	bAngry = true;

	// jako v Metinu: kdo prasti jednoho, ma proti sobe celou smecku
	if (const AMonsterPack* Pack = Cast<AMonsterPack>(GetOwner()))
	{
		Pack->Enrage();
	}

	if (Stats->IsDead())
	{
		HandleDeath();
		return;
	}

	GetCharacterMovement()->AddImpulse(DamageImpulse * Row.Knockback, true);

	// uder prerusi utok, ale bosse ne
	if (Row.Knockback > 0.3f)
	{
		Stun(0.3f);
		if (Anim)
		{
			Anim->PlayAction(Row.Hit);
		}
	}
}

void AMonster::HandleDeath()
{
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetCharacterMovement()->DisableMovement();
	SetLifeSpan(CorpseTime);

	// velka monstra maji hlubsi hlas
	ACombatGameMode::PlaySfx(this, FName("Smrt"), 0.6f, 90.0f / (Row.HalfHeight * Row.Scale + 20.0f));

	if (Anim)
	{
		Anim->PlayAction(Row.Death, 1.0f, true);
	}

	const float Growth = static_cast<float>(Stats->Level - 1);
	if (ACombatPlayerController* PC = Cast<ACombatPlayerController>(GetWorld()->GetFirstPlayerController()))
	{
		PC->GainXP(FMath::RoundToInt(Row.XP * (1.0f + 0.3f * Growth)));
		PC->QuestEvent(EQuestKind::Kill, Kind);
	}

	ALootPickup::DropFrom(this, FMath::RoundToInt(Row.Yang * (1.0f + 0.2f * Growth)), Row.WeaponDrop, Row.WeaponDropChance, Stats->Level, Row.Knockback > 0.3f ? 0.06f : 1.0f);
}
