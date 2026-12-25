// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.


#include "CombatCharacter.h"
#include "Components/CapsuleComponent.h"
#include "Components/WidgetComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Camera/CameraComponent.h"
#include "EnhancedInputSubsystems.h"
#include "EnhancedInputComponent.h"
#include "CombatLifeBar.h"
#include "Engine/DamageEvents.h"
#include "TimerManager.h"
#include "Engine/LocalPlayer.h"
#include "CombatPlayerController.h"
#include "Combat/StatsComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Combat/SkillsComponent.h"
#include "CombatGameMode.h"
#include "Engine/OverlapResult.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollection.h"
#include "Kismet/KismetMaterialLibrary.h"
#include "Animation/AnimSequence.h"
#include "GameFramework/RootMotionSource.h"
#include "World/FlashEffect.h"
#include "World/MetinStone.h"
#include "World/Monster.h"

ACombatCharacter::ACombatCharacter()
{
	PrimaryActorTick.bCanEverTick = true;

	// Set size for collision capsule
	GetCapsuleComponent()->InitCapsuleSize(35.0f, 90.0f);

	// Configure character movement
	GetCharacterMovement()->MaxWalkSpeed = 600.0f;

	// hrdina ma vzdy nejjemnejsi model, s hrubsim by jeho vlajici latka shodila hru, viz AMonster
	GetMesh()->SetForcedLOD(1);

	// create the camera boom
	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);

	CameraBoom->TargetArmLength = DefaultCameraDistance;
	CameraBoom->bUsePawnControlRotation = true;
	CameraBoom->bEnableCameraLag = true;
	CameraBoom->bEnableCameraRotationLag = false;

	// create the orbiting camera
	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	FollowCamera->bUsePawnControlRotation = false;

	// create the life bar widget component
	LifeBar = CreateDefaultSubobject<UWidgetComponent>(TEXT("LifeBar"));
	LifeBar->SetupAttachment(RootComponent);

	// create the stats
	Stats = CreateDefaultSubobject<UStatsComponent>(TEXT("Stats"));
	Stats->MaxHP = 200.0f;
	Stats->Defense = 3.0f;

	Skills = CreateDefaultSubobject<USkillsComponent>(TEXT("Skills"));

	// create the sword. Hits are resolved by SweepWeapon, so the mesh needs no collision
	WeaponMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("WeaponMesh"));
	WeaponMesh->SetupAttachment(GetMesh());

	// the glowing circles of the skills belong on the ground only
	GetMesh()->SetReceivesDecals(false);
	WeaponMesh->SetReceivesDecals(false);

	// a shadow map of its own: the armor casts sharp shadows on itself
	GetMesh()->bCastInsetShadow = true;
	WeaponMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	HelmetMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("HelmetMesh"));
	HelmetMesh->SetupAttachment(GetMesh());
	HelmetMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	// set the player tag
	Tags.Add(FName("Player"));
}

void ACombatCharacter::Move(const FInputActionValue& Value)
{
	// input is a Vector2D
	FVector2D MovementVector = Value.Get<FVector2D>();

	// route the input
	DoMove(MovementVector.X, MovementVector.Y);
}

void ACombatCharacter::Look(const FInputActionValue& Value)
{
	FVector2D LookAxisVector = Value.Get<FVector2D>();

	// route the input
	DoLook(LookAxisVector.X, LookAxisVector.Y);
}

void ACombatCharacter::MouseLook(const FInputActionValue& Value)
{
	const APlayerController* PC = GetController<APlayerController>();

	if (PC && PC->IsInputKeyDown(EKeys::RightMouseButton))
	{
		Look(Value);
	}
}

void ACombatCharacter::Zoom(const FInputActionValue& Value)
{
	CameraBoom->TargetArmLength = FMath::Clamp(CameraBoom->TargetArmLength - Value.Get<float>() * CameraZoomStep, CameraZoomRange.X, CameraZoomRange.Y);
}

void ACombatCharacter::ComboAttackPressed()
{
	// route the input
	DoComboAttackStart();
}

void ACombatCharacter::ComboAttackReleased()
{
	// route the input
	DoComboAttackEnd();
}

void ACombatCharacter::ToggleCamera()
{
	// call the BP hook
	BP_ToggleCamera();
}

void ACombatCharacter::DoMove(float Right, float Forward)
{
	if (GetController() != nullptr)
	{
		// find out which way is forward
		const FRotator Rotation = GetController()->GetControlRotation();
		const FRotator YawRotation(0, Rotation.Yaw, 0);

		// get forward vector
		const FVector ForwardDirection = FRotationMatrix(YawRotation).GetUnitAxis(EAxis::X);

		// get right vector
		const FVector RightDirection = FRotationMatrix(YawRotation).GetUnitAxis(EAxis::Y);

		// add movement
		AddMovementInput(ForwardDirection, Forward);
		AddMovementInput(RightDirection, Right);
	}
}

void ACombatCharacter::DoLook(float Yaw, float Pitch)
{
	if (GetController() != nullptr)
	{
		// add yaw and pitch input to controller
		AddControllerYawInput(Yaw);
		AddControllerPitchInput(Pitch);
	}
}

void ACombatCharacter::DoComboAttackStart()
{
	bAttackHeld = true;

	// are we already playing an attack animation?
	if (bIsAttacking || Skills->IsBusy())
	{
		// a click during the swing is never lost, the next hit follows
		bAttackQueued = true;

		return;
	}

	StartHit(0);
}

void ACombatCharacter::DoComboAttackEnd()
{
	bAttackHeld = false;
}

void ACombatCharacter::ResetHP()
{
	// reset the current HP total
	Stats->Refill();

	// update the life bar
	LifeBarWidget->SetLifePercentage(1.0f);
}

void ACombatCharacter::StartHit(int32 Index)
{
	if (!Anim || !Combo.IsValidIndex(Index) || Stats->IsDead())
	{
		return;
	}

	const FAttackMove& Hit = Combo[Index];
	const float Rate = Hit.Rate * Weapon.AttackSpeed;

	ComboCount = Index;
	AttackTime = 0.0f;
	bHitDone = false;
	bAttackQueued = false;
	SetAttacking(true);

	FaceMoveInput();

	// notify enemies they are about to be attacked
	NotifyEnemiesOfIncomingAttack();

	Anim->PlayAction(Hit.Animation, Rate);
	ACombatGameMode::PlaySfx(this, FName("Svih"), 0.5f, Index == Combo.Num() - 1 ? 0.8f : 1.0f);

	// step into the hit, the animation itself stays in place; stop at the enemy, otherwise the next swing misses it behind our back
	FHitResult Front;
	// with a direction key held the hero fights his way forward
	const FVector Step = GetActorForwardVector() * Hit.Lunge * (GetLastMovementInputVector().IsNearlyZero() ? 1.0f : 2.0f);
	const bool bEnemyInWay = GetWorld()->SweepSingleByObjectType(Front, GetActorLocation(), GetActorLocation() + Step, FQuat::Identity,
		FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeSphere(60.0f), FCollisionQueryParams(NAME_None, false, this));
	const float LungeTime = FMath::Max(0.05f, Hit.HitTime / Rate);
	TSharedPtr<FRootMotionSource_ConstantForce> Force = MakeShared<FRootMotionSource_ConstantForce>();
	Force->InstanceName = FName("Lunge");
	Force->AccumulateMode = ERootMotionAccumulateMode::Override;
	Force->Priority = 5;
	Force->Force = Step * (bEnemyInWay ? Front.Time : 1.0f) / LungeTime;
	Force->Duration = LungeTime;
	Force->Settings.SetFlag(ERootMotionSourceSettingsFlags::IgnoreZAccumulate);
	Force->FinishVelocityParams.Mode = ERootMotionFinishVelocityMode::SetVelocity;
	GetCharacterMovement()->ApplyRootMotionSource(Force);
}

void ACombatCharacter::ContinueAttack(float DeltaSeconds)
{
	const FAttackMove& Hit = Combo[ComboCount];
	AttackTime += DeltaSeconds * Hit.Rate * Weapon.AttackSpeed;

	if (!bHitDone && AttackTime >= Hit.HitTime)
	{
		bHitDone = true;
		DoAttackTrace(NAME_None);
	}

	if (AttackTime < Hit.NextTime)
	{
		return;
	}

	if (bAttackHeld || bAttackQueued)
	{
		StartHit((ComboCount + 1) % Combo.Num());
	}
	else if (!GetLastMovementInputVector().IsNearlyZero())
	{
		// walking away cancels the rest of the swing
		SetAttacking(false);
		Anim->StopSlotAnimation(0.2f, UMetinAnim::Slot);
	}
	else if (!Hit.Animation || AttackTime >= Hit.Animation->GetPlayLength())
	{
		SetAttacking(false);
	}
}

void ACombatCharacter::SetAttacking(bool bAttacking)
{
	bIsAttacking = bAttacking;

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->MaxWalkSpeed = (bAttacking ? 1.0f : GetClass()->GetDefaultObject<ACombatCharacter>()->GetCharacterMovement()->MaxWalkSpeed * (bSprinting ? 1.5f : 1.0f));
	Movement->bOrientRotationToMovement = !bAttacking;
}

void ACombatCharacter::UpdateSprint(float DeltaSeconds)
{
	const APlayerController* PC = GetController<APlayerController>();
	const bool bWants = PC && PC->IsInputKeyDown(EKeys::LeftShift) && !bIsAttacking && !Stats->IsDead() && GetVelocity().SizeSquared2D() > FMath::Square(100.0f);

	// out of breath he has to rest a moment, otherwise the sprint would stutter at zero
	const bool bSprint = bWants && Stamina > (bSprinting ? 0.0f : 20.0f);
	Stamina = FMath::Clamp(Stamina + (bSprint ? -18.0f : 25.0f) * DeltaSeconds, 0.0f, MaxStamina);

	if (bSprint != bSprinting)
	{
		bSprinting = bSprint;
		SetAttacking(bIsAttacking);
	}
}

void ACombatCharacter::FaceMoveInput()
{
	FVector Direction = GetLastMovementInputVector();

	// a standing hero strikes in front of him and only straightens the blow to the nearest enemy there; behind he turns just for one at his heels
	if (Direction.IsNearlyZero())
	{
		TArray<FOverlapResult> Overlaps;
		FCollisionObjectQueryParams ObjectParams;
		ObjectParams.AddObjectTypesToQuery(ECC_Pawn);
		ObjectParams.AddObjectTypesToQuery(ECC_WorldDynamic);
		GetWorld()->OverlapMultiByObjectType(Overlaps, GetActorLocation(), FQuat::Identity, ObjectParams, FCollisionShape::MakeSphere(350.0f), FCollisionQueryParams(NAME_None, false, this));

		float Best = TNumericLimits<float>::Max();
		for (const FOverlapResult& Overlap : Overlaps)
		{
			const FVector To = Overlap.GetActor() ? (Overlap.GetActor()->GetActorLocation() - GetActorLocation()).GetSafeNormal2D() : FVector::ZeroVector;
			if (Cast<ICombatDamageable>(Overlap.GetActor()) && !To.IsNearlyZero())
			{
				const float Distance = GetHorizontalDistanceTo(Overlap.GetActor());
				const float Front = To | GetActorForwardVector();
				const float Score = Distance * (1.5f - Front) + (Front < 0.0f ? 1000.0f : 0.0f);
				if (Score < Best && (Front >= 0.0f || Distance < 200.0f))
				{
					Best = Score;
					Direction = To;
				}
			}
		}
	}

	if (!Direction.IsNearlyZero())
	{
		SetActorRotation(FRotator(0.0f, Direction.Rotation().Yaw, 0.0f));
	}
}

void ACombatCharacter::DoAttackTrace(FName DamageSourceBone)
{
	// skills only borrow the animation, they deal their damage themselves
	if (!bIsAttacking || Skills->IsBusy())
	{
		return;
	}

	// the blade keeps hitting for a while, so a fast swing doesn't skip targets between frames
	SwingHitActors.Reset();
	SwingTimeLeft = SwingDuration;
	SweepWeapon();
}

void ACombatCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (!Stats->IsDead())
	{
		Stats->MP = FMath::Min(Stats->MaxMP, Stats->MP + Stats->MaxMP * 0.01f * ManaRegenPercent * DeltaSeconds);
	}

	UpdateSprint(DeltaSeconds);

	// trava se pred hrdinou rozestoupi a ve vode jdou kruhy, viz hero_collection() v Tools/make_nature.py
	if (Ground && IsLocallyControlled())
	{
		const FVector Feet = GetActorLocation() - FVector(0.0, 0.0, 90.0);
		UKismetMaterialLibrary::SetVectorParameterValue(this, Ground, FName("Hero"), FLinearColor(Feet.X, Feet.Y, Feet.Z, GetVelocity().Size2D()));
	}

	if (SwingTimeLeft > 0.0f)
	{
		SwingTimeLeft -= DeltaSeconds;
		SweepWeapon();
	}

	if (bIsAttacking)
	{
		ContinueAttack(DeltaSeconds);
	}
}

void ACombatCharacter::SetWeapon(const FWeaponRow& NewWeapon, bool bShines)
{
	Weapon = NewWeapon;
	WeaponMesh->SetStaticMesh(Weapon.Mesh);
	bWeaponShines = bShines;
	SetWeaponGlow(Skills->GetDamageMultiplier() > 1.0f);
}

void ACombatCharacter::SetArmor(float Defense, float HP, USkeletalMesh* Look, UStaticMesh* Helmet, bool bShield)
{
	ArmorDefense = Defense;
	ArmorHP = HP;
	UpdateStats();

	if (Look && Look != GetMesh()->GetSkeletalMeshAsset())
	{
		GetMesh()->SetSkeletalMesh(Look);
	}
	HelmetMesh->SetStaticMesh(Helmet);
	bShieldWorn = bShield;
	if (HasActorBegunPlay())
	{
		SetupLook();
	}
}

void ACombatCharacter::UpdateStats()
{
	const UStatsComponent* Base = GetClass()->GetDefaultObject<ACombatCharacter>()->Stats;
	const float Gained = static_cast<float>(Stats->Level - 1);

	Stats->MaxHP = FMath::RoundToFloat(Base->MaxHP + HPPerLevel * Gained + ArmorHP);
	Stats->MaxMP = Base->MaxMP + MPPerLevel * Gained;
	Stats->Attack = Base->Attack + AttackPerLevel * Gained;
	Stats->Defense = Base->Defense + DefensePerLevel * Gained + ArmorDefense;
	Stats->HP = FMath::Min(Stats->HP, Stats->MaxHP);
}

void ACombatCharacter::SetLevel(int32 Level)
{
	Stats->Level = Level;
	UpdateStats();

	// the first possession comes before BeginPlay creates the life bar
	if (LifeBarWidget)
	{
		ResetHP();
	}
}

void ACombatCharacter::CancelAttack()
{
	SetAttacking(false);
	SwingTimeLeft = 0.0f;
	bAttackQueued = false;
}

void ACombatCharacter::DoJump()
{
	if (Stats->IsDead() || Skills->IsBusy())
	{
		return;
	}
	if (bIsAttacking)
	{
		CancelAttack();
		Anim->StopSlotAnimation(0.1f, UMetinAnim::Slot);
	}
	Jump();
}

void ACombatCharacter::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit);

	// the button may still be held from before the jump
	if (!Skills->IsBusy())
	{
		ResumeAttack();
	}
}

void ACombatCharacter::ResumeAttack()
{
	if ((bAttackHeld || bAttackQueued) && !bIsAttacking)
	{
		StartHit(0);
	}
}

void ACombatCharacter::PlaySkillAnimation(int32 Index)
{
	if (Anim && SkillMoves.IsValidIndex(Index))
	{
		Anim->PlayAction(SkillMoves[Index].Animation, SkillMoves[Index].Rate);
	}
}

void ACombatCharacter::SetWeaponGlow(bool bGlow)
{
	const ACombatGameMode* Mode = GetWorld()->GetAuthGameMode<ACombatGameMode>();

	if (!WeaponGlow && Mode && Mode->GlowMaterial)
	{
		WeaponGlow = UMaterialInstanceDynamic::Create(Mode->GlowMaterial, this);
	}
	if (WeaponGlow)
	{
		WeaponGlow->SetVectorParameterValue(FName("Color"), bGlow ? FLinearColor(0.07f, 0.24f, 0.6f) : FLinearColor(0.35f, 0.2f, 0.04f));
	}

	WeaponMesh->SetOverlayMaterial(bGlow || bWeaponShines ? WeaponGlow : nullptr);
}

void ACombatCharacter::HitActor(AActor* Victim, const FVector& HitLocation, float Power, const FVector& Impulse)
{
	float Damage = (Stats->Attack + Weapon.Damage) * Power * Skills->GetDamageMultiplier() * FMath::FRandRange(0.9f, 1.1f);

	if (ACombatPlayerController* PC = GetController<ACombatPlayerController>())
	{
		// the enemy we hit becomes the target in the HUD
		PC->SetTarget(Victim->FindComponentByClass<UStatsComponent>());

		const AMonster* Monster = Cast<AMonster>(Victim);
		const float Against = Victim->IsA<AMetinStone>() ? PC->GetBonus(EItemBonus::Stones) : !Monster ? 0.0f : PC->GetBonus(Monster->IsOrc() ? EItemBonus::Orcs : EItemBonus::Animals);
		Damage *= 1.0f + 0.01f * (PC->GetBonus(EItemBonus::Attack) + Against);

		if (FMath::FRand() * 100.0f < PC->GetBonus(EItemBonus::Critical))
		{
			Damage *= 2.0f;
			AFlashEffect::SpawnLight(Victim, FLinearColor(1.0f, 0.7f, 0.15f), 90.0f, 700.0f, 0.25f);
		}
		Stats->HP = FMath::Min(Stats->MaxHP, Stats->HP + Damage * 0.01f * PC->GetBonus(EItemBonus::Vampire));
	}

	// pass the damage event to the actor
	CastChecked<ICombatDamageable>(Victim)->ApplyDamage(Damage, this, HitLocation, Impulse);
	ACombatGameMode::PlaySfx(Victim, FName("Zasah"), 0.7f, Power > 1.0f ? 0.85f : 1.0f);

	// call the BP handler to play effects, etc.
	DealtDamage(Damage, HitLocation);
}

void ACombatCharacter::HitAround(float Radius, float Power, float KnockAway, float KnockUp, float StunSeconds, TSet<TWeakObjectPtr<AActor>>* AlreadyHit)
{
	TArray<FOverlapResult> Overlaps;
	TSet<TWeakObjectPtr<AActor>> HitNow;
	TSet<TWeakObjectPtr<AActor>>& Done = AlreadyHit ? *AlreadyHit : HitNow;

	FCollisionObjectQueryParams ObjectParams;
	ObjectParams.AddObjectTypesToQuery(ECC_Pawn);
	ObjectParams.AddObjectTypesToQuery(ECC_WorldDynamic);

	FCollisionQueryParams QueryParams;
	QueryParams.AddIgnoredActor(this);

	GetWorld()->OverlapMultiByObjectType(Overlaps, GetActorLocation(), FQuat::Identity, ObjectParams, FCollisionShape::MakeSphere(Radius), QueryParams);

	for (const FOverlapResult& Overlap : Overlaps)
	{
		AActor* Victim = Overlap.GetActor();

		// one actor can overlap with several components
		if (!Cast<ICombatDamageable>(Victim) || Done.Contains(Victim))
		{
			continue;
		}
		Done.Add(Victim);

		const FVector Away = (Victim->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
		HitActor(Victim, Victim->GetActorLocation(), Power, Away * KnockAway + FVector::UpVector * KnockUp);

		if (AMonster* Monster = StunSeconds > 0.0f ? Cast<AMonster>(Victim) : nullptr)
		{
			Monster->Stun(StunSeconds);
		}
	}
}

void ACombatCharacter::SweepWeapon()
{
	TArray<FHitResult> OutHits;
	TArray<FHitResult> FrontHits;

	// sweep from the hilt to the tip of the blade
	const FVector BladeStart = WeaponMesh->GetComponentLocation();
	const FVector BladeEnd = BladeStart + (WeaponMesh->GetUpVector() * Weapon.Reach);

	// and from the body forward, so every hit is a wide cleave even when the lunge carries us between the enemies
	const FVector FrontStart = GetActorLocation();
	const FVector FrontEnd = FrontStart + (GetActorForwardVector() * Weapon.Reach);

	// check for pawn and world dynamic collision object types
	FCollisionObjectQueryParams ObjectParams;
	ObjectParams.AddObjectTypesToQuery(ECC_Pawn);
	ObjectParams.AddObjectTypesToQuery(ECC_WorldDynamic);

	// use a sphere shape for the sweep
	FCollisionShape CollisionShape;
	CollisionShape.SetSphere(MeleeTraceRadius);

	// ignore self
	FCollisionQueryParams QueryParams;
	QueryParams.AddIgnoredActor(this);

	GetWorld()->SweepMultiByObjectType(OutHits, BladeStart, BladeEnd, FQuat::Identity, ObjectParams, CollisionShape, QueryParams);
	// the first hits push the pack apart, the finisher has to reach the ones already at our sides
	const bool bFinisher = ComboCount == Combo.Num() - 1;
	GetWorld()->SweepMultiByObjectType(FrontHits, FrontStart, FrontEnd, FQuat::Identity, ObjectParams, FCollisionShape::MakeSphere(MeleeFrontRadius * (bFinisher ? 1.5f : 1.0f)), QueryParams);
	OutHits.Append(FrontHits);

	if (OutHits.Num() > 0)
	{
		// iterate over each object hit
		for (const FHitResult& CurrentHit : OutHits)
		{
			AActor* Victim = CurrentHit.GetActor();

			// check if we've hit a damageable actor
			ICombatDamageable* Damageable = Cast<ICombatDamageable>(Victim);

			if (Damageable && !SwingHitActors.Contains(Victim))
			{
				const FVector Away = (Victim->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();

				// only the finisher hits behind our back
				if (!bFinisher && (Away | GetActorForwardVector()) < -0.3f)
				{
					continue;
				}

				SwingHitActors.Add(Victim);

				// a blade that starts inside the victim reports no usable impact point
				const FVector HitLocation = CurrentHit.bStartPenetrating ? Victim->GetActorLocation() : FVector(CurrentHit.ImpactPoint);

				// knock upwards and away from the attacker
				const FVector Impulse = (Away * (bFinisher ? FinisherKnockbackImpulse : MeleeKnockbackImpulse)) + (FVector::UpVector * MeleeLaunchImpulse);

				HitActor(Victim, HitLocation, bFinisher ? FinisherDamageMultiplier : 1.0f, Impulse);
			}
		}
	}
}

void ACombatCharacter::NotifyEnemiesOfIncomingAttack()
{
	// sweep for objects in front of the character to be hit by the attack
	TArray<FHitResult> OutHits;

	// start at the actor location, sweep forward
	const FVector TraceStart = GetActorLocation();
	const FVector TraceEnd = TraceStart + (GetActorForwardVector() * DangerTraceDistance);

	// check for pawn object types only
	FCollisionObjectQueryParams ObjectParams;
	ObjectParams.AddObjectTypesToQuery(ECC_Pawn);

	// use a sphere shape for the sweep
	FCollisionShape CollisionShape;
	CollisionShape.SetSphere(DangerTraceRadius);

	// ignore self
	FCollisionQueryParams QueryParams;
	QueryParams.AddIgnoredActor(this);

	if (GetWorld()->SweepMultiByObjectType(OutHits, TraceStart, TraceEnd, FQuat::Identity, ObjectParams, CollisionShape, QueryParams))
	{
		// iterate over each object hit
		for (const FHitResult& CurrentHit : OutHits)
		{
			// check if we've hit a damageable actor
			ICombatDamageable* Damageable = Cast<ICombatDamageable>(CurrentHit.GetActor());

			if (Damageable)
			{
				// notify the enemy
				Damageable->NotifyDanger(GetActorLocation(), this);
			}
		}
	}
}

void ACombatCharacter::ApplyDamage(float Damage, AActor* DamageCauser, const FVector& DamageLocation, const FVector& DamageImpulse)
{
	// pass the damage event to the actor
	FDamageEvent DamageEvent;
	const float ActualDamage = TakeDamage(Damage, DamageEvent, nullptr, DamageCauser);

	// only process knockback and effects if we received nonzero damage
	if (ActualDamage > 0.0f)
	{
		// apply the knockback impulse
		GetCharacterMovement()->AddImpulse(DamageImpulse, true);

		// pass control to BP to play effects, etc.
		ReceivedDamage(ActualDamage, DamageLocation, DamageImpulse.GetSafeNormal());

		// behem rozhovoru je videt jen tvar postavy, pri utoku se kamera vraci
		if (ACombatPlayerController* PC = Cast<ACombatPlayerController>(GetController()); PC && PC->GetTalkPanel())
		{
			PC->CloseTalk();
		}
	}

}

void ACombatCharacter::HandleDeath()
{
	// disable movement while we're dead
	GetCharacterMovement()->DisableMovement();

	bIsAttacking = false;
	if (Anim)
	{
		Anim->PlayAction(DeathAnimation, 1.0f, true);
	}

	// hide the life bar
	LifeBar->SetHiddenInGame(true);

	// pull back the camera
	GetCameraBoom()->TargetArmLength = DeathCameraDistance;

	// schedule respawning
	GetWorld()->GetTimerManager().SetTimer(RespawnTimer, this, &ACombatCharacter::RespawnCharacter, RespawnTime, false);
}

void ACombatCharacter::ApplyHealing(float Healing, AActor* Healer)
{
	if (!Stats->IsDead())
	{
		Stats->HP = FMath::Min(Stats->MaxHP, Stats->HP + Healing);
		LifeBarWidget->SetLifePercentage(Stats->GetHPPercent());
	}
}

void ACombatCharacter::NotifyDanger(const FVector& DangerLocation, AActor* DangerSource)
{
	// stub
}

void ACombatCharacter::RespawnCharacter()
{
	// destroy the character and let it be respawned by the Player Controller
	Destroy();
}

float ACombatCharacter::TakeDamage(float Damage, struct FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
	const float ActualDamage = Stats->TakeHit(Damage, GetActorLocation());

	// already dead or not hurt
	if (ActualDamage <= 0.0f)
	{
		return 0.0f;
	}

	ACombatGameMode::PlaySfx(this, FName("Rana"), 0.6f);

	// have we run out of HP?
	if (Stats->IsDead())
	{
		// die
		HandleDeath();
	}
	else
	{
		// update the life bar
		LifeBarWidget->SetLifePercentage(Stats->GetHPPercent());
	}

	// return the received damage amount
	return ActualDamage;
}

void ACombatCharacter::BeginPlay()
{
	Super::BeginPlay();

	// get the life bar from the widget component
	LifeBarWidget = Cast<UCombatLifeBar>(LifeBar->GetUserWidgetObject());
	check(LifeBarWidget);

	Ground = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Metin/Nature/MPC_Hrdina.MPC_Hrdina"));

	// initialize the camera
	GetCameraBoom()->TargetArmLength = DefaultCameraDistance;

	// set the life bar color
	LifeBarWidget->SetBarColor(LifeBarColor);

	// reset HP to maximum
	ResetHP();

	SetupLook();
}

void ACombatCharacter::SetupLook()
{
	Anim = UMetinAnim::Setup(GetMesh(), Moves);

	// the model has its own sword, the one picked in the inventory replaces it
	if (!HiddenBone.IsNone())
	{
		GetMesh()->HideBoneByName(HiddenBone, PBO_None);
	}
	WeaponMesh->AttachToComponent(GetMesh(), FAttachmentTransformRules::SnapToTargetIncludingScale, WeaponBone);
	// a hidden bone has zero scale, the weapon keeps its own
	WeaponMesh->SetUsingAbsoluteScale(true);
	WeaponMesh->SetRelativeTransform(WeaponGrip);

	// the helmet model stands upright around the head bone of the reference pose
	const FName Head("head");
	const FQuat Upright = FQuat(FMatrix(GetMesh()->GetSkeletalMeshAsset()->GetComposedRefPoseMatrix(Head)).GetMatrixWithoutScale()).Inverse();
	HelmetMesh->AttachToComponent(GetMesh(), FAttachmentTransformRules::SnapToTargetIncludingScale, Head);
	HelmetMesh->SetRelativeRotation(Upright);

	// every model carries a shield, only a worn one is visible
	for (const FName& Bone : { FName("shield_inner"), FName("shield_outer") })
	{
		bShieldWorn ? GetMesh()->UnHideBoneByName(Bone) : GetMesh()->HideBoneByName(Bone, PBO_None);
	}
}

void ACombatCharacter::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	Super::EndPlay(EndPlayReason);

	// clear the respawn timer
	GetWorld()->GetTimerManager().ClearTimer(RespawnTimer);
}

void ACombatCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	// Set up action bindings
	if (UEnhancedInputComponent* EnhancedInputComponent = Cast<UEnhancedInputComponent>(PlayerInputComponent))
	{
		// Moving
		EnhancedInputComponent->BindAction(MoveAction, ETriggerEvent::Triggered, this, &ACombatCharacter::Move);

		// Jumping
		EnhancedInputComponent->BindAction(JumpAction, ETriggerEvent::Started, this, &ACombatCharacter::DoJump);
		EnhancedInputComponent->BindAction(JumpAction, ETriggerEvent::Completed, this, &ACharacter::StopJumping);

		// Looking
		EnhancedInputComponent->BindAction(LookAction, ETriggerEvent::Triggered, this, &ACombatCharacter::Look);
		EnhancedInputComponent->BindAction(MouseLookAction, ETriggerEvent::Triggered, this, &ACombatCharacter::MouseLook);
		EnhancedInputComponent->BindAction(ZoomAction, ETriggerEvent::Triggered, this, &ACombatCharacter::Zoom);

		// Combo Attack
		EnhancedInputComponent->BindAction(ComboAttackAction, ETriggerEvent::Started, this, &ACombatCharacter::ComboAttackPressed);
		EnhancedInputComponent->BindAction(ComboAttackAction, ETriggerEvent::Completed, this, &ACombatCharacter::ComboAttackReleased);

		// Camera Side Toggle
		EnhancedInputComponent->BindAction(ToggleCameraAction, ETriggerEvent::Triggered, this, &ACombatCharacter::ToggleCamera);
	}
}

void ACombatCharacter::NotifyControllerChanged()
{
	Super::NotifyControllerChanged();

	// update the respawn transform on the Player Controller
	if (ACombatPlayerController* PC = Cast<ACombatPlayerController>(GetController()))
	{
		PC->SetRespawnTransform(GetActorTransform());
	}
}

