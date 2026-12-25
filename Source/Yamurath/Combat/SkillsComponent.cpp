#include "Combat/SkillsComponent.h"
#include "Combat/Language.h"
#include "Animation/AnimInstance.h"
#include "Combat/MetinHUD.h"
#include "Combat/StatsComponent.h"
#include "CombatCharacter.h"
#include "CombatGameMode.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/RootMotionSource.h"
#include "World/FlashEffect.h"

enum ESkillIndex { Aura, Spin, Dash, Slam };

static constexpr float SpinTime = 0.6f;
static constexpr int32 SpinHits = 3;
static constexpr float DashTime = 0.25f;
static constexpr float SlamFallTime = 0.35f;
static constexpr float SlamTime = 0.5f;

static FSkill MakeSkill(const TCHAR* Name, float Mana, float Cooldown, float Power, float Radius)
{
	FSkill Skill;
	Skill.Name = FText::FromString(Name);
	Skill.Mana = Mana;
	Skill.Cooldown = Cooldown;
	Skill.Power = Power;
	Skill.Radius = Radius;
	return Skill;
}

USkillsComponent::USkillsComponent()
{
	PrimaryComponentTick.bCanEverTick = true;

	Skills.Add(MakeSkill(TEXT("Aura meče"), 15.0f, 30.0f, 1.4f, 0.0f));
	Skills.Add(MakeSkill(TEXT("Točivý sek"), 12.0f, 6.0f, 0.8f, 300.0f));
	Skills.Add(MakeSkill(TEXT("Výpad"), 10.0f, 8.0f, 1.2f, 150.0f));
	Skills.Add(MakeSkill(TEXT("Úder do země"), 20.0f, 14.0f, 2.2f, 500.0f));
}

float USkillsComponent::GetDamageMultiplier() const
{
	return GetWorld()->GetTimeSeconds() < AuraEnd ? Skills[Aura].Power : 1.0f;
}

float USkillsComponent::GetCooldownLeft(int32 Index) const
{
	return static_cast<float>(FMath::Max(0.0, Skills[Index].ReadyTime - GetWorld()->GetTimeSeconds()));
}

bool USkillsComponent::Use(int32 Index)
{
	ACombatCharacter* Character = CastChecked<ACombatCharacter>(GetOwner());
	UStatsComponent* Stats = Character->GetStats();

	if (!Skills.IsValidIndex(Index) || IsBusy() || Stats->IsDead() || GetCooldownLeft(Index) > 0.0f)
	{
		return false;
	}

	FSkill& Skill = Skills[Index];
	if (Stats->MP < Skill.Mana)
	{
		AMetinHUD::ShowMessage(Character, Tr(TEXT("Málo many")), FLinearColor(0.4f, 0.6f, 1.0f));
		return false;
	}

	Stats->MP -= Skill.Mana;
	Skill.ReadyTime = GetWorld()->GetTimeSeconds() + Skill.Cooldown;

	// uder do zeme zazni az pri dopadu
	const FName SkillSounds[] = { FName("Aura"), FName("Toceni"), FName("Vypad"), FName("Svih") };
	ACombatGameMode::PlaySfx(Character, SkillSounds[Index], 1.0f);

	const ACombatGameMode* Mode = GetWorld()->GetAuthGameMode<ACombatGameMode>();
	UStaticMesh* Ring = Mode ? Mode->RingMesh : nullptr;
	const FVector Feet = Character->GetActorLocation() - FVector(0.0f, 0.0f, 80.0f);

	if (Index == Aura)
	{
		AuraEnd = GetWorld()->GetTimeSeconds() + AuraDuration;
		bAuraVisible = true;
		Character->SetWeaponGlow(true);
		if (!Character->IsAttacking() && Character->GetVelocity().IsNearlyZero())
		{
			Character->PlaySkillAnimation(Aura);
		}
		AFlashEffect::Spawn(GetWorld(), Ring, Feet, FLinearColor(0.2f, 0.5f, 1.0f), FVector(2.5f), FVector(0.5f, 0.5f, 1.0f), 0.6f, Character);
		ACombatGameMode::PlayFx(Character, "Aura", FVector(0.0, 0.0, -90.0), 1.0f, true);
		AFlashEffect::SpawnLight(Character, FLinearColor(0.2f, 0.5f, 1.0f), 60.0f, 1100.0f, 1.4f);
		AFlashEffect::SpawnSeal(Character, "Znak1", FLinearColor(0.2f, 0.55f, 1.0f), 260.0f, 2.2f);
		return true;
	}

	Active = Index;
	Age = 0.0f;
	HitsDone = 0;
	DashHits.Reset();
	MeshRotation = Character->GetMesh()->GetRelativeRotation();
	Character->CancelAttack();
	Character->FaceMoveInput();
	Character->PlaySkillAnimation(Index);

	if (Index == Spin)
	{
		AFlashEffect::Spawn(GetWorld(), Ring, Feet + FVector(0.0f, 0.0f, 80.0f), FLinearColor(0.8f, 0.9f, 1.0f), FVector(0.8f), FVector(Skill.Radius / 100.0f), SpinTime, Character);
		ACombatGameMode::PlayFx(Character, "Toceni", FVector::ZeroVector, 1.0f, true);
		AFlashEffect::SpawnLight(Character, FLinearColor(0.35f, 0.95f, 0.9f), 40.0f, 900.0f, 0.9f);
		AFlashEffect::SpawnSeal(Character, "Znak2", FLinearColor(0.2f, 1.0f, 0.85f), Skill.Radius, 1.1f);
	}
	else if (Index == Dash)
	{
		Character->GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);

		TSharedPtr<FRootMotionSource_ConstantForce> Force = MakeShared<FRootMotionSource_ConstantForce>();
		Force->InstanceName = FName("Dash");
		Force->AccumulateMode = ERootMotionAccumulateMode::Override;
		Force->Priority = 10;
		Force->Force = Character->GetActorForwardVector() * DashSpeed;
		Force->Duration = DashTime;
		Force->FinishVelocityParams.Mode = ERootMotionFinishVelocityMode::ClampVelocity;
		Force->FinishVelocityParams.ClampVelocity = 400.0f;
		Character->GetCharacterMovement()->ApplyRootMotionSource(Force);
		ACombatGameMode::PlayFx(Character, "Vypad", FVector::ZeroVector, 1.0f, true);
		AFlashEffect::SpawnLight(Character, FLinearColor(1.0f, 0.7f, 0.25f), 40.0f, 900.0f, 0.7f);
	}
	else
	{
		Character->LaunchCharacter(FVector(0.0f, 0.0f, 520.0f), false, true);
	}

	return true;
}

void USkillsComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	ACombatCharacter* Character = CastChecked<ACombatCharacter>(GetOwner());

	if (bAuraVisible && GetWorld()->GetTimeSeconds() >= AuraEnd)
	{
		bAuraVisible = false;
		Character->SetWeaponGlow(false);
	}

	if (!IsBusy())
	{
		return;
	}

	Age += DeltaTime;
	const FSkill& Skill = Skills[Active];

	if (Character->GetStats()->IsDead())
	{
		Finish();
	}
	else if (Active == Spin)
	{
		Character->GetMesh()->SetRelativeRotation(MeshRotation + FRotator(0.0f, 720.0f * FMath::Min(1.0f, Age / SpinTime), 0.0f));

		while (HitsDone < SpinHits && Age >= SpinTime * (HitsDone + 0.5f) / SpinHits)
		{
			++HitsDone;
			Character->HitAround(Skill.Radius, Skill.Power, HitsDone == SpinHits ? 500.0f : 0.0f, 120.0f, 0.0f);
		}
		if (Age >= SpinTime)
		{
			Finish();
		}
	}
	else if (Active == Dash)
	{
		Character->HitAround(Skill.Radius, Skill.Power, 0.0f, 100.0f, StunDuration, &DashHits);
		if (Age >= DashTime)
		{
			Finish();
		}
	}
	else if (Active == Slam)
	{
		if (Age >= SlamFallTime && HitsDone == 0)
		{
			++HitsDone;
			Character->GetCharacterMovement()->Velocity.Z = -1800.0f;
		}
		if (Age >= SlamTime)
		{
			ACombatGameMode::PlaySfx(Character, FName("Dopad"));
			Character->HitAround(Skill.Radius, Skill.Power, 700.0f, 420.0f, 1.0f);
			if (const ACombatGameMode* Mode = GetWorld()->GetAuthGameMode<ACombatGameMode>())
			{
				const FVector Feet = Character->GetActorLocation() - FVector(0.0f, 0.0f, 70.0f);
				AFlashEffect::Spawn(GetWorld(), Mode->RingMesh, Feet, FLinearColor(1.0f, 0.5f, 0.15f), FVector(0.5f), FVector(Skill.Radius / 100.0f), 0.6f);
				ACombatGameMode::PlayFx(Character, "Dopad", FVector(0.0, 0.0, -90.0));
				AFlashEffect::SpawnLight(Character, FLinearColor(1.0f, 0.42f, 0.1f), 110.0f, 1400.0f, 0.9f, false);
				AFlashEffect::SpawnSeal(Character, "Znak4", FLinearColor(1.0f, 0.38f, 0.08f), Skill.Radius, 1.3f, false);
			}
			Finish();
		}
	}
}

void USkillsComponent::Finish()
{
	ACombatCharacter* Character = CastChecked<ACombatCharacter>(GetOwner());

	if (Active == Dash)
	{
		Character->GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	}
	if (Active == Spin)
	{
		Character->GetMesh()->SetRelativeRotation(MeshRotation);
	}

	Active = INDEX_NONE;
	Character->ResumeAttack();
}