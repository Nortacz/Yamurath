#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "MetinAnim.generated.h"

class UAnimSequence;

/** Pohyby jedne postavy. Rychlost je ta, pri ktere animaci neklouzou nohy (pri velikosti 1). */
USTRUCT(BlueprintType)
struct FMoveSet
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Moves")
	TObjectPtr<UAnimSequence> Idle;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Moves")
	TObjectPtr<UAnimSequence> Walk;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Moves")
	TObjectPtr<UAnimSequence> Run;

	/** Beh naklonene do zatacky, nemusi byt */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Moves")
	TObjectPtr<UAnimSequence> RunLeft;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Moves")
	TObjectPtr<UAnimSequence> RunRight;

	/** Dobrzdeni z behu a dopad na misto, nemusi byt */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Moves")
	TObjectPtr<UAnimSequence> Stop;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Moves")
	TObjectPtr<UAnimSequence> Land;

	/** Odraz: prehraji se za sebou, potom se drzi Air */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Moves")
	TArray<TObjectPtr<UAnimSequence>> TakeOff;

	/** Kdyz chybi, ve vzduchu se bezi */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Moves")
	TObjectPtr<UAnimSequence> Air;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Moves", meta=(ClampMin=1, Units="cm/s"))
	float WalkSpeed = 150.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Moves", meta=(ClampMin=1, Units="cm/s"))
	float RunSpeed = 500.0f;
};

/** Jeden uder nebo skill: animace a kdy v ni co nastane (v sekundach animace) */
USTRUCT(BlueprintType)
struct FAttackMove
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Attack")
	TObjectPtr<UAnimSequence> Animation;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Attack", meta=(ClampMin=0, Units="s"))
	float HitTime = 0.25f;

	/** Odkdy smi navazat dalsi uder nebo pohyb */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Attack", meta=(ClampMin=0, Units="s"))
	float NextTime = 0.5f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Attack", meta=(ClampMin=0.1))
	float Rate = 1.0f;

	/** O kolik postava pri uderu postoupi */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Attack", meta=(Units="cm"))
	float Lunge = 90.0f;
};

/** Animace bez grafu: prolina klid, chuzi, beh, zataceni, dobrzdeni a skok podle pohybu postavy a pres ne hraje montaze (utoky, smrt) */
UCLASS(Transient)
class UMetinAnim : public UAnimInstance
{
	GENERATED_BODY()

public:

	static const FName Slot;

	/** Pripravi kostru postavy a vrati jeji animaci */
	static UMetinAnim* Setup(USkeletalMeshComponent* Mesh, const FMoveSet& NewMoves);

	/** Prehraje akci pres cele telo. bStay = zustane v posledni poze (smrt). */
	UAnimMontage* PlayAction(UAnimSequence* Action, float Rate = 1.0f, bool bStay = false);

	UPROPERTY()
	FMoveSet Moves;

protected:

	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
};
