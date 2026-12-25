// Copyright Epic Games, Inc. All Rights Reserved.
// Use of this file is governed by the Unreal Engine End User License Agreement in LICENSE.txt (https://www.unrealengine.com/eula), unless a custom license from Epic governs your use.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "CombatAttacker.h"
#include "CombatDamageable.h"
#include "Combat/WeaponRow.h"
#include "World/MetinAnim.h"
#include "CombatCharacter.generated.h"

class USpringArmComponent;
class UCameraComponent;
class UInputAction;
struct FInputActionValue;
class UCombatLifeBar;
class UWidgetComponent;
class UStatsComponent;
class UStaticMesh;
class USkillsComponent;
class UMaterialInstanceDynamic;
class UStaticMeshComponent;

DECLARE_LOG_CATEGORY_EXTERN(LogCombatCharacter, Log, All);

/**
 *  An enhanced Third Person Character with melee combat capabilities:
 *  - Combo attack string
 *  - Damage dealing and reaction
 *  - Death
 *  - Respawning
 */
UCLASS(abstract)
class ACombatCharacter : public ACharacter, public ICombatAttacker, public ICombatDamageable
{
	GENERATED_BODY()

	/** Camera boom positioning the camera behind the character */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta = (AllowPrivateAccess = "true"))
	USpringArmComponent* CameraBoom;

	/** Follow camera */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta = (AllowPrivateAccess = "true"))
	UCameraComponent* FollowCamera;

	/** Life bar widget component */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta = (AllowPrivateAccess = "true"))
	UWidgetComponent* LifeBar;

	/** HP, MP, attack and defense */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta = (AllowPrivateAccess = "true"))
	UStatsComponent* Stats;

	/** Sword held in the right hand */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta = (AllowPrivateAccess = "true"))
	UStaticMeshComponent* WeaponMesh;

	/** Skills on keys 1 to 4 */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Components", meta = (AllowPrivateAccess = "true"))
	USkillsComponent* Skills;

	/** Helmet from the inventory, worn on the head bone */
	UPROPERTY(VisibleAnywhere, Category="Components")
	TObjectPtr<UStaticMeshComponent> HelmetMesh;

	bool bShieldWorn = false;

	/** Glow drawn over the sword while the aura is active, or always on a sword upgraded to +7 */
	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> WeaponGlow;

protected:

	/** Jump Input Action */
	UPROPERTY(EditAnywhere, Category ="Input")
	UInputAction* JumpAction;

	/** Move Input Action */
	UPROPERTY(EditAnywhere, Category ="Input")
	UInputAction* MoveAction;

	/** Look Input Action */
	UPROPERTY(EditAnywhere, Category ="Input")
	UInputAction* LookAction;

	/** Mouse Look Input Action */
	UPROPERTY(EditAnywhere, Category="Input")
	UInputAction* MouseLookAction;

	/** Combo Attack Input Action */
	UPROPERTY(EditAnywhere, Category ="Input")
	UInputAction* ComboAttackAction;

	/** Toggle Camera Side Input Action */
	UPROPERTY(EditAnywhere, Category ="Input")
	UInputAction* ToggleCameraAction;

	/** Camera Zoom Input Action (mouse wheel) */
	UPROPERTY(EditAnywhere, Category ="Input")
	UInputAction* ZoomAction;

	/** Life bar widget fill color */
	UPROPERTY(EditAnywhere, Category="Damage")
	FLinearColor LifeBarColor;

	/** Pointer to the life bar widget */
	UPROPERTY(EditAnywhere, Category="Damage")
	TObjectPtr<UCombatLifeBar> LifeBarWidget;

	/** The attack button was pressed during the current swing or skill */
	bool bAttackQueued = false;

	/** If true, the character is currently playing an attack animation */
	bool bIsAttacking = false;

	/** Left Shift is held, the hero is running and still has breath */
	bool bSprinting = false;

	float Stamina = 100.0f;

	/** Drains or refills the stamina and sets the walking speed */
	void UpdateSprint(float DeltaSeconds);

	/** If true, the attack button is held and the combo keeps going */
	bool bAttackHeld = false;

	/** Equipped sword, copied from the weapon table */
	FWeaponRow Weapon;

	/** The sword glows gold even without the aura */
	bool bWeaponShines = false;

	/** Thickness of the sphere swept along the blade */
	UPROPERTY(EditAnywhere, Category="Melee Attack|Trace", meta = (ClampMin = 0, ClampMax = 200, Units = "cm"))
	float MeleeTraceRadius = 45.0f;

	/** Hit zone around the body, stretched forward by the sword's reach. The first hits ignore enemies behind us */
	UPROPERTY(EditAnywhere, Category="Melee Attack|Trace", meta = (ClampMin = 0, ClampMax = 300, Units = "cm"))
	float MeleeFrontRadius = 100.0f;

	/** How long the blade keeps hitting after the attack notify */
	UPROPERTY(EditAnywhere, Category="Melee Attack|Trace", meta = (ClampMin = 0, ClampMax = 1, Units = "s"))
	float SwingDuration = 0.15f;

	/** Time left in the current swing */
	float SwingTimeLeft = 0.0f;

	/** Actors already hit by the current swing, so each one is hit only once */
	TSet<TWeakObjectPtr<AActor>> SwingHitActors;

	/** Distance ahead of the character that enemies will be notified of incoming attacks */
	UPROPERTY(EditAnywhere, Category="Melee Attack|Trace", meta = (ClampMin = 0, ClampMax = 500, Units="cm"))
	float DangerTraceDistance = 300.0f;

	/** Radius of the sphere trace to notify enemies of incoming attacks */
	UPROPERTY(EditAnywhere, Category="Melee Attack|Trace", meta = (ClampMin = 0, ClampMax = 200, Units = "cm"))
	float DangerTraceRadius = 100.0f;

	/** Knockback of the first three combo hits. Small, so the pack stays in reach */
	UPROPERTY(EditAnywhere, Category="Melee Attack|Damage", meta = (ClampMin = 0, ClampMax = 2000, Units = "cm/s"))
	float MeleeKnockbackImpulse = 60.0f;

	/** Upwards impulse of every hit. Must stay above 0: the hit reaction ends when the victim lands */
	UPROPERTY(EditAnywhere, Category="Melee Attack|Damage", meta = (ClampMin = 50, ClampMax = 1000, Units = "cm/s"))
	float MeleeLaunchImpulse = 150.0f;

	/** Knockback of the 4th hit, clears the crowd */
	UPROPERTY(EditAnywhere, Category="Melee Attack|Damage", meta = (ClampMin = 0, ClampMax = 3000, Units = "cm/s"))
	float FinisherKnockbackImpulse = 900.0f;

	/** Damage multiplier of the 4th hit */
	UPROPERTY(EditAnywhere, Category="Melee Attack|Damage", meta = (ClampMin = 1, ClampMax = 10))
	float FinisherDamageMultiplier = 1.8f;

	/** Hits of the combo in order, the last one is the finisher */
	UPROPERTY(EditAnywhere, Category="Melee Attack|Combo")
	TArray<FAttackMove> Combo;

	/** Animations of the skills in the order of USkillsComponent::Skills */
	UPROPERTY(EditAnywhere, Category="Melee Attack|Combo")
	TArray<FAttackMove> SkillMoves;

	/** Index of the current stage of the melee attack combo */
	int32 ComboCount = 0;

	/** Position in the animation of the current hit */
	float AttackTime = 0.0f;

	/** The current hit has already dealt its damage */
	bool bHitDone = false;

	/** Camera boom length while the character is dead */
	UPROPERTY(EditAnywhere, Category="Camera", meta = (ClampMin = 0, ClampMax = 1000, Units = "cm"))
	float DeathCameraDistance = 400.0f;

	/** Camera boom length when the character respawns */
	UPROPERTY(EditAnywhere, Category="Camera", meta = (ClampMin = 0, ClampMax = 1000, Units = "cm"))
	float DefaultCameraDistance = 650.0f;

	/** Closest and farthest camera distance reachable with the mouse wheel */
	UPROPERTY(EditAnywhere, Category="Camera", meta = (Units = "cm"))
	FVector2D CameraZoomRange = FVector2D(250.0, 1100.0);

	/** Camera distance change per mouse wheel step */
	UPROPERTY(EditAnywhere, Category="Camera", meta = (ClampMin = 1, Units = "cm"))
	float CameraZoomStep = 80.0f;

	/** Standing, walking, running and jumping */
	UPROPERTY(EditAnywhere, Category="Look")
	FMoveSet Moves;

	UPROPERTY(EditAnywhere, Category="Look")
	TObjectPtr<UAnimSequence> DeathAnimation;

	/** Bone that carries the sword */
	UPROPERTY(EditAnywhere, Category="Look")
	FName WeaponBone;

	/** Where the grip is relative to the hand; the blade points up (Z) in the weapon model */
	UPROPERTY(EditAnywhere, Category="Look")
	FTransform WeaponGrip;

	/** Bone of the sword that is built into the model */
	UPROPERTY(EditAnywhere, Category="Look")
	FName HiddenBone;

	UPROPERTY()
	TObjectPtr<UMetinAnim> Anim;

	/** What every level adds to the stats set in the Blueprint */
	UPROPERTY(EditAnywhere, Category="Leveling")
	float HPPerLevel = 25.0f;

	UPROPERTY(EditAnywhere, Category="Leveling")
	float MPPerLevel = 5.0f;

	UPROPERTY(EditAnywhere, Category="Leveling")
	float AttackPerLevel = 3.0f;

	UPROPERTY(EditAnywhere, Category="Leveling")
	float DefensePerLevel = 1.0f;

	/** Mana regained every second, in percent of the maximum */
	UPROPERTY(EditAnywhere, Category="Leveling", meta = (ClampMin = 0))
	float ManaRegenPercent = 4.0f;

	/** Poloha hrdiny pro materialy travy a vody */
	UPROPERTY(Transient)
	TObjectPtr<class UMaterialParameterCollection> Ground;

	/** Time to wait before respawning the character */
	UPROPERTY(EditAnywhere, Category="Respawn", meta = (ClampMin = 0, ClampMax = 10, Units = "s"))
	float RespawnTime = 3.0f;

	/** Character respawn timer */
	FTimerHandle RespawnTimer;

public:

	/** Constructor */
	ACombatCharacter();

protected:

	/** Called for movement input */
	void Move(const FInputActionValue& Value);

	/** Called for looking input */
	void Look(const FInputActionValue& Value);

	/** Called for mouse look input. Rotates the camera only while the right button is held */
	void MouseLook(const FInputActionValue& Value);

	/** Called for mouse wheel input */
	void Zoom(const FInputActionValue& Value);

	/** Called for jump input, interrupts the swing */
	void DoJump();

	virtual void Landed(const FHitResult& Hit) override;

	/** Called for combo attack input */
	void ComboAttackPressed();

	/** Called for combo attack input released */
	void ComboAttackReleased();

	/** Called for toggle camera side input */
	void ToggleCamera();

	/** BP hook to animate the camera side switch */
	UFUNCTION(BlueprintImplementableEvent, Category="Combat")
	void BP_ToggleCamera();

public:

	/** Handles move inputs from either controls or UI interfaces */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoMove(float Right, float Forward);

	/** Handles look inputs from either controls or UI interfaces */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoLook(float Yaw, float Pitch);

	/** Handles combo attack pressed from either controls or UI interfaces */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoComboAttackStart();

	/** Handles combo attack released from either controls or UI interfaces */
	UFUNCTION(BlueprintCallable, Category="Input")
	virtual void DoComboAttackEnd();

protected:

	/** Stats from the class, the level and the armor together */
	void UpdateStats();

	/** Animations, sword in the hand and hidden bones. Needed again after every change of the model */
	void SetupLook();

	float ArmorDefense = 0.0f;
	float ArmorHP = 0.0f;

	/** Resets the character's current HP to maximum */
	void ResetHP();

	/** Starts one hit of the combo */
	void StartHit(int32 Index);

	/** Deals the damage and chains the hits at the right moment of the animation */
	void ContinueAttack(float DeltaSeconds);

	/** The character stands its ground while attacking */
	void SetAttacking(bool bAttacking);

	/** Hits everything the blade currently touches */
	void SweepWeapon();

	/** Rolls the damage and applies one hit to one victim */
	void HitActor(AActor* Victim, const FVector& HitLocation, float Power, const FVector& Impulse);

public:

	// ~begin CombatAttacker interface

	/** Performs the collision check for an attack */
	virtual void DoAttackTrace(FName DamageSourceBone) override;

	/** Only for animations with notifies, ours are timed by FAttackMove */
	virtual void CheckCombo() override {}
	virtual void CheckChargedAttack() override {}

	// ~end CombatAttacker interface

	// ~begin CombatDamageable interface

	/** Notifies nearby enemies that an attack is coming so they can react */
	void NotifyEnemiesOfIncomingAttack();

	/** Handles damage and knockback events */
	virtual void ApplyDamage(float Damage, AActor* DamageCauser, const FVector& DamageLocation, const FVector& DamageImpulse) override;

	/** Handles death events */
	virtual void HandleDeath() override;

	/** Handles healing events */
	virtual void ApplyHealing(float Healing, AActor* Healer) override;

	/** Allows reaction to incoming attacks */
	virtual void NotifyDanger(const FVector& DangerLocation, AActor* DangerSource) override;

	// ~end CombatDamageable interface

	/** Called from the respawn timer to destroy and re-create the character */
	void RespawnCharacter();

public:

	/** Overrides the default TakeDamage functionality */
	virtual float TakeDamage(float Damage, struct FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser) override;

protected:

	/** Blueprint handler to play damage dealt effects */
	UFUNCTION(BlueprintImplementableEvent, Category="Combat")
	void DealtDamage(float Damage, const FVector& ImpactPoint);

	/** Blueprint handler to play damage received effects */
	UFUNCTION(BlueprintImplementableEvent, Category="Combat")
	void ReceivedDamage(float Damage, const FVector& ImpactPoint, const FVector& DamageDirection);

protected:

	/** Initialization */
	virtual void BeginPlay() override;

	/** Cleanup */
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	/** Continues the current weapon swing */
	virtual void Tick(float DeltaSeconds) override;

	/** Handles input bindings */
	virtual void SetupPlayerInputComponent(class UInputComponent* PlayerInputComponent) override;

	/** Handles possessed initialization */
	virtual void NotifyControllerChanged() override;

public:

	/** Puts a sword into the character's hand */
	void SetWeapon(const FWeaponRow& NewWeapon, bool bShines = false);

	const FWeaponRow& GetWeapon() const { return Weapon; }

	/** Puts on armor: bonuses of all pieces together and the look of the body. Nothing in Look keeps the current one */
	void SetArmor(float Defense, float HP, USkeletalMesh* Look, UStaticMesh* Helmet, bool bShield);

	/** Sets the stats for the level and refills HP and MP */
	void SetLevel(int32 Level);

	/** Turns the character to the pressed direction, or to the nearest enemy when standing, so every combo hit can be aimed */
	void FaceMoveInput();

	/** Skill hit: everything within the radius, including enemies behind us. Victims in AlreadyHit are skipped and new ones added */
	void HitAround(float Radius, float Power, float KnockAway, float KnockUp, float StunSeconds, TSet<TWeakObjectPtr<AActor>>* AlreadyHit = nullptr);

	/** Stops the combo so a skill can start */
	void CancelAttack();

	/** Goes on attacking after a skill if the button is still held */
	void ResumeAttack();

	void PlaySkillAnimation(int32 Index);

	bool IsAttacking() const { return bIsAttacking; }

	static constexpr float MaxStamina = 100.0f;

	float GetStamina() const { return Stamina; }

	bool IsSprinting() const { return bSprinting; }

	void SetWeaponGlow(bool bGlow);

	UStatsComponent* GetStats() const { return Stats; }

	USkillsComponent* GetSkills() const { return Skills; }

	/** Returns CameraBoom subobject **/
	FORCEINLINE class USpringArmComponent* GetCameraBoom() const { return CameraBoom; }

	/** Returns FollowCamera subobject **/
	FORCEINLINE class UCameraComponent* GetFollowCamera() const { return FollowCamera; }
};
