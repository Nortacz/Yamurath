#include "Combat/Language.h"
#include "Misc/ConfigCacheIni.h"
#include "Yamurath.h"

static int32 GLanguage = INDEX_NONE;

int32 Language::Get()
{
	if (GLanguage == INDEX_NONE)
	{
		GLanguage = 0;
		GConfig->GetInt(TEXT("Yamurath"), TEXT("Language"), GLanguage, GGameUserSettingsIni);
	}
	return GLanguage;
}

void Language::Set(int32 NewLanguage)
{
	GLanguage = NewLanguage;
	GConfig->SetInt(TEXT("Yamurath"), TEXT("Language"), GLanguage, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
}

FString Tr(const FString& Czech)
{
	if (Language::Get() == 0 || Czech.IsEmpty())
	{
		return Czech;
	}

	static const TMap<FString, FString> English = []()
	{
		TMap<FString, FString> Texts;
		if (const UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Metin/Texts/DT_Texts.DT_Texts")))
		{
			Table->ForeachRow<FLanguageRow>(TEXT("Tr"), [&Texts](const FName&, const FLanguageRow& Row) { Texts.Add(Row.Czech, Row.English); });
		}
		else
		{
			UE_LOG(LogYamurath, Error, TEXT("Chybi tabulka prekladu DT_Texts"));
		}
		return Texts;
	}();
	const FString* Found = English.Find(Czech);
	return Found ? *Found : Czech;
}

FString Tr(const FString& Czech, const FStringFormatOrderedArguments& Values)
{
	return FString::Format(*Tr(Czech), Values);
}
