#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "Language.generated.h"

/** Jeden text hry. Zdrojem je cestina, kazdy dalsi jazyk ma svuj sloupec */
USTRUCT(BlueprintType)
struct FLanguageRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere)
	FString Czech;

	UPROPERTY(EditAnywhere)
	FString English;
};

namespace Language
{
	/** 0 cestina, 1 anglictina */
	int32 Get();
	void Set(int32 NewLanguage);
}

/** Text ve zvolenem jazyce podle tabulky DT_Texts z Tools/make_texts.py. Co v ni chybi, zustane cesky */
FString Tr(const FString& Czech);
inline FString Tr(const FText& Czech) { return Tr(Czech.ToString()); }

/** Totez s doplnenim hodnot na mista {0}, {1}... */
FString Tr(const FString& Czech, const FStringFormatOrderedArguments& Values);
