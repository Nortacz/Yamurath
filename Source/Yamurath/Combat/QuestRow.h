#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "QuestRow.generated.h"

UENUM(BlueprintType)
enum class EQuestKind : uint8
{
	/** Zabit Count monster z Targets */
	Kill,
	/** Rozbit Count kamenu Yamur; Targets jsou jejich jmena, prazdne = kterykoli */
	Stone,
	/** Dojit na misto Place */
	Visit,
	/** Jen dojit za postavou Receiver */
	Talk
};

/** Stav ukolu pro hrace */
enum class EQuestState : uint8
{
	Locked,
	Offered,
	Active,
	Ready,
	Done
};

/** Jeden ukol v tabulce DT_Quests, plni ji Tools/make_quests.py */
USTRUCT(BlueprintType)
struct FQuestRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Quest")
	FText Title;

	/** Id postavy, ktera ukol dava, viz ASmith::Id */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Quest")
	FName Giver;

	/** Komu se splneny ukol odevzda, prazdne = tomu, kdo ho dal */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Quest")
	FName Receiver;

	/** Co postava rekne pri nabidce, behem ukolu a po splneni */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Quest", meta=(MultiLine=true))
	FText Offer;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Quest", meta=(MultiLine=true))
	FText Waiting;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Quest", meta=(MultiLine=true))
	FText Thanks;

	/** Kratky radek na obrazovku, treba "Zab vlky" */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Quest")
	FText Task;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Quest")
	EQuestKind Kind = EQuestKind::Kill;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Quest")
	TArray<FName> Targets;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Quest", meta=(ClampMin=0))
	int32 Count = 1;

	/** Od jakeho levelu a po kterem ukolu se nabidne */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Quest", meta=(ClampMin=1))
	int32 Level = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Quest")
	FName After;

	/** Druhy den se nabidne znovu a odmena roste s levelem hrace */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Quest")
	bool bDaily = false;

	/** Kde se plni, kvuli mape; nula = nikde konkretne */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Quest", meta=(Units="cm"))
	FVector2D Place = FVector2D::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Reward")
	int32 XP = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Reward")
	int32 Yang = 0;

	/** Radek z DT_Weapons nebo DT_Armor a kolik bonusu bude vec mit */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Reward")
	FName Item;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Reward", meta=(ClampMin=0, ClampMax=3))
	int32 ItemBonuses = 0;
};
