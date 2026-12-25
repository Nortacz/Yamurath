#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "FaceAnim.generated.h"

class UAnimSequence;

/** Rysy tvare, aby lide se stejnym modelem hlavy nevypadali jako bratri; 0 = jako v modelu, bezne -1 az 1 */
USTRUCT(BlueprintType)
struct FFaceShape
{
	GENERATED_BODY()

	/** Velikost celisti */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Face")
	float Jaw = 0.0f;

	/** Plne nebo propadle tvare */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Face")
	float Cheeks = 0.0f;

	/** Zdvizene nebo stazene oboci */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Face")
	float Brow = 0.0f;

	/** Uzsi oci */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Face")
	float Eyes = 0.0f;

	/** Koutky ust nahoru nebo dolu */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Face")
	float Smile = 0.0f;

	/** Vesnican: vetsi hlava, kratsi krk a uzsi ramena; telo je po statnem hrdinovi a hlava na nem vypada mala */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Face")
	float Build = 0.0f;
};

/** Hraje jednu animaci dokola a pres ni hybe oblicejem: usta podle reci, mrkani a pohled na hrace */
UCLASS(Transient)
class UFaceAnim : public UAnimSingleNodeInstance
{
	GENERATED_BODY()

public:

	static UFaceAnim* Play(USkeletalMeshComponent* Mesh, UAnimSequence* Idle);

	/** Otevreni ust, 0 az 1 */
	float Mouth = 0.0f;

	/** O kolik je hlava otocena za hracem, ve stupnich; kladne doprava a nahoru */
	FVector2f Look = FVector2f::ZeroVector;

	FFaceShape Shape;

protected:

	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
};
