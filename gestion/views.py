import os
from django.conf import settings
from weasyprint import HTML
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from .models import Client, Fournisseur, Produit, Stock, MouvementStock, Livraison, ProduitPropose, Commande, CustomUser
from django.db.models import Q, F, Sum
from django.http import HttpResponse
from django.template.loader import get_template
from xhtml2pdf import pisa
from django.shortcuts import get_object_or_404
from django.http import HttpResponse
from django.template.loader import render_to_string
import weasyprint
import pathlib
from .forms import ClientRegisterForm, FournisseurProfileForm, LivraisonForm, ProduitProposeForm
from functools import wraps

# LOGIN
def custom_login(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            if user.role == 'client':
                return redirect('dashboard_client')
            elif user.role == 'fournisseur':
                return redirect('fournisseur_dashboard')
            else:
                return redirect('dashboard')
        else:
            return render(request, 'gestion/login.html', {'error': 'Identifiants incorrects'})
    return render(request, 'gestion/login.html')

def custom_logout(request):
    logout(request)
    return redirect('login')

# DASHBOARD
from django.db.models import Sum

@login_required
def dashboard(request):
    total_produits = Produit.objects.count()
    total_clients = Client.objects.count()
    total_fournisseurs = Fournisseur.objects.count()
    total_stock = Stock.objects.count()

    # Top 5 produits les plus vendus (somme des quantités commandées par produit)
    top_produits = (
        Commande.objects
        .values('produit__designation')
        .annotate(total_vente=Sum('quantite'))
        .order_by('-total_vente')[:5]
    )
    labels = [p['produit__designation'] for p in top_produits]
    data = [p['total_vente'] for p in top_produits]

    return render(request, 'gestion/dashboard.html', {
        'total_produits': total_produits,
        'total_clients': total_clients,
        'total_fournisseurs': total_fournisseurs,
        'total_stock': total_stock,
        'chart_labels': labels,
        'chart_data': data,
    })


# PRODUITS
@login_required
def produits(request):
    query = request.GET.get("q", "")
    per_page = request.GET.get("per_page", 10)

    qs = Produit.objects.all()

    if query:
        qs = qs.filter(designation__icontains=query)

    paginator = Paginator(qs, per_page)
    page = request.GET.get("page")

    try:
        produits_page = paginator.get_page(page)
    except PageNotAnInteger:
        produits_page = paginator.get_page(1)
    except EmptyPage:
        produits_page = paginator.get_page(1)  # ou paginator.get_page(paginator.num_pages)

    context = {
        "produits": produits_page,
        "query": query,
        "per_page": per_page,
        "per_page_options": [10, 25, 50, 100],
    }
    return render(request, "gestion/produits/liste.html", context)


@login_required
def ajouter_produit(request):
    fournisseurs = Fournisseur.objects.all()

    if request.method == "POST":
        reference = request.POST.get("reference")
        designation = request.POST.get("designation")
        prix = request.POST.get("prix")
        quantite = request.POST.get("quantite")
        fournisseur_id = request.POST.get("fournisseur")
        image = request.FILES.get("image")

        # Validation quantité
        try:
            quantite_int = int(quantite)
            if quantite_int < 1:
                messages.error(request, "La quantité doit être au moins 1.", extra_tags="produit")
                return render(request, "gestion/produits/ajouter.html", {"fournisseurs": fournisseurs})
        except ValueError:
            messages.error(request, "Quantité invalide.", extra_tags="produit")
            return render(request, "gestion/produits/ajouter.html", {"fournisseurs": fournisseurs})

        # Validation fournisseur
        try:
            fournisseur = Fournisseur.objects.get(id=fournisseur_id)
        except Fournisseur.DoesNotExist:
            messages.error(request, "Fournisseur invalide.", extra_tags="produit")
            return render(request, "gestion/produits/ajouter.html", {"fournisseurs": fournisseurs})

        # Création produit
        produit = Produit(
            reference=reference,
            designation=designation,
            prix=prix,
            quantite=quantite_int,
            fournisseur=fournisseur,
            image=image
        )
        produit.save()

        # Message avec tag personnalisé
        messages.success(request, "Produit ajouté avec succès.", extra_tags="produit")
        return redirect("produits")

    return render(request, "gestion/produits/ajouter.html", {"fournisseurs": fournisseurs})

@login_required
def modifier_produit(request, id):
    produit = get_object_or_404(Produit, id=id)
    fournisseurs = Fournisseur.objects.all()

    if request.method == 'POST':
        produit.reference = request.POST.get('reference')
        produit.designation = request.POST.get('designation')
        produit.prix = float(request.POST.get('prix'))
        produit.quantite = int(request.POST.get('quantite'))
        produit.fournisseur_id = request.POST.get('fournisseur')

        # Gestion de l'image si un nouveau fichier est envoyé
        if 'image' in request.FILES:
            produit.image = request.FILES['image']

        produit.save()

        messages.success(request, "Produit modifié avec succès.")

        # Redirection vers la même page pour voir le toast
        return redirect('modifier_produit', id=produit.id)

    return render(request, 'gestion/produits/modifier.html', {
        'produit': produit,
        'fournisseurs': fournisseurs
    })

@login_required
def supprimer_produit(request, id):
    produit = get_object_or_404(Produit, id=id)
    produit.delete()
    return redirect('produits')



#client
@login_required
def clients(request):
    query = request.GET.get('q', '')
    per_page = request.GET.get('per_page', 10)
    try:
        per_page = int(per_page)
    except ValueError:
        per_page = 10

    per_page_options = [5, 10, 20, 50]

    clients_qs = Client.objects.all()
    if query:
        clients_qs = clients_qs.filter(nom__icontains=query)  # ou autre filtre

    paginator = Paginator(clients_qs, per_page)
    page_number = request.GET.get('page')
    clients_page = paginator.get_page(page_number)

    context = {
        'clients': clients_page,
        'query': query,
        'per_page': per_page,
        'per_page_options': per_page_options,
    }
    return render(request, 'gestion/clients/liste.html', context)




@login_required
def ajouter_client(request):
    if request.method == "POST":
        Client.objects.create(
            nom     = request.POST["nom"],
            prenom  = request.POST["prenom"],
            email   = request.POST["email"],
            tel     = request.POST.get("tel",""),
            adresse = request.POST.get("adresse",""),
        )
        messages.success(request, "Client ajouté.")
        return redirect("clients")
    return render(request, "gestion/clients/ajouter.html", {"client": None})

@login_required
def modifier_client(request, client_id):
    client = get_object_or_404(Client, id=client_id)
    if request.method == "POST":
        client.nom     = request.POST["nom"]
        client.prenom  = request.POST["prenom"]
        client.email   = request.POST["email"]
        client.tel     = request.POST.get("tel","")
        client.adresse = request.POST.get("adresse","")
        client.save()
        messages.success(request, "Client modifié.")
        return redirect("clients")
    return render(request, "gestion/clients/modifier.html", {"client": client})

@login_required
def supprimer_client(request, client_id):
    client = get_object_or_404(Client, id=client_id)
    client.delete()
    messages.success(request, "Client supprimé.")
    return redirect("clients")



@login_required
def fournisseurs(request):
    query = request.GET.get("q", "")
    per_page = request.GET.get("per_page", 10)
    try:
        per_page = int(per_page)
    except ValueError:
        per_page = 10
    per_page_options = [5, 10, 20, 50]

    qs = Fournisseur.objects.all().order_by("libelle")
    if query:
        qs = qs.filter(libelle__icontains=query)

    paginator = Paginator(qs, per_page)
    page = request.GET.get("page")
    try:
        fournisseurs_page = paginator.get_page(page)
    except (PageNotAnInteger, EmptyPage):
        fournisseurs_page = paginator.get_page(1)

    return render(request, "gestion/fournisseur/liste.html", {
        "fournisseurs":    fournisseurs_page,
        "query":           query,
        "per_page":        per_page,
        "per_page_options": per_page_options,
    })

@login_required
def ajouter_fournisseur(request):
    if request.method == "POST":
        Fournisseur.objects.create(
            libelle = request.POST.get("libelle", ""),
            email   = request.POST.get("email", ""),
            tel     = request.POST.get("tel", ""),
            adresse = request.POST.get("adresse", ""),
        )
        messages.success(request, "Fournisseur ajouté.")
        return redirect("fournisseurs")
    return render(request, "gestion/fournisseur/ajouter.html", {"fournisseur": None})

@login_required
def modifier_fournisseur(request, fournisseur_id):
    fournisseur = get_object_or_404(Fournisseur, id=fournisseur_id)
    if request.method == "POST":
        fournisseur.libelle = request.POST.get("libelle", "")
        fournisseur.email   = request.POST.get("email", "")
        fournisseur.tel     = request.POST.get("tel", "")
        fournisseur.adresse = request.POST.get("adresse", "")
        fournisseur.save()
        messages.success(request, "Fournisseur modifié.")
        return redirect("fournisseurs")
    return render(request, "gestion/fournisseur/modifier.html", {"fournisseur": fournisseur})

@login_required
def supprimer_fournisseur(request, fournisseur_id):
    # si tu veux forcer POST :
    if request.method == "POST":
        fournisseur = get_object_or_404(Fournisseur, id=fournisseur_id)
        fournisseur.delete()
        messages.success(request, "Fournisseur supprimé.")
    return redirect("fournisseurs")


def rapport_produit(request, id):
    produit = get_object_or_404(Produit, id=id)

    if produit.image:
        # Construction du chemin absolu avec pathlib
        image_path = pathlib.Path(settings.MEDIA_ROOT) / produit.image.name
        # Formatage du chemin en URL file:// pour Windows (3 slashs + slash avant chaque dossier)
        image_url = f'file:///{image_path.as_posix()}'
    else:
        image_url = None

    html_string = render_to_string('gestion/produits/rapport.html', {
        'produit': produit,
        'image_url': image_url
    })

    # IMPORTANT : indiquer base_url pour aider WeasyPrint à résoudre les chemins locaux
    html = HTML(string=html_string, base_url=settings.MEDIA_ROOT)
    result = html.write_pdf()

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename=rapport_produit_{produit.id}.pdf'
    response.write(result)
    print("IMAGE PATH = ", image_url)
    return response

@login_required
def stock_list(request):
    stocks = Stock.objects.all().order_by('-date_creation')
    return render(request, 'gestion/stock/liste_stocks.html', {'stocks': stocks})

@login_required
def ajouter_stock(request):
    if request.method == 'POST':
        nom = request.POST.get('nom', '').strip()
        emplacement = request.POST.get('emplacement', '').strip()
        Stock.objects.create(nom=nom, emplacement=emplacement)
        messages.success(request, "Stock créé avec succès.")
        return redirect('stock')
    return render(request, 'gestion/stock/ajouter_stock.html')

@login_required
def detail_stock(request, stock_id):
    stock = get_object_or_404(Stock, id=stock_id)
    # on récupère l'historique des mouvements
    mouvements = MouvementStock.objects.filter(stock=stock).select_related('produit').order_by('-date')
    # on récupère **tous** les produits pour le <select>
    produits = Produit.objects.all().order_by('designation')

    return render(request, 'gestion/stock/detail.html', {
        'stock':     stock,
        'mouvements': mouvements,
        'produits':  produits,    # ← maintenant définie !
    })
@login_required
def ajouter_mouvement(request, stock_id):
    stock = get_object_or_404(Stock, id=stock_id)
    if request.method == 'POST':
        produit = get_object_or_404(Produit, id=request.POST['produit'])
        q_entree = int(request.POST.get('entree', 0))
        q_sortie = int(request.POST.get('sortie', 0))

        # Création du mouvement
        MouvementStock.objects.create(
            stock=stock,
            produit=produit,
            quantite_entree=q_entree,
            quantite_sortie=q_sortie
        )

        # Mise à jour de la quantité réelle
        produit.quantite = produit.quantite + q_entree - q_sortie
        produit.save()

        # Message d’alerte si besoin
        if produit.en_alerte:
            messages.warning(
                request,
                f"⚠️ Stock bas pour « {produit.designation} » "
                f"(reste : {produit.quantite}, seuil : {produit.seuil})"
            )

        messages.success(request, "Mouvement ajouté.")
        return redirect('detail_stock', stock_id=stock.id)

    produits = Produit.objects.all().order_by('designation')
    return render(request, 'gestion/stock/ajouter_mouvement.html', {
        'stock': stock,
        'produits': produits
    })

@login_required
def pdf_rapport_stock(request, stock_id):
    stock = get_object_or_404(Stock, id=stock_id)
    mouvements = MouvementStock.objects.filter(stock=stock).select_related('produit')
    html_string = render_to_string('gestion/stock/rapport_stock.html', {
        'stock': stock,
        'mouvements': mouvements,
    })
    html = HTML(string=html_string, base_url=settings.MEDIA_ROOT)
    pdf = html.write_pdf()
    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename=rapport_stock_{stock_id}.pdf'
    return response

def register_client(request):
    if request.method == 'POST':
        form = ClientRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = 'client'
            user.save()

            Client.objects.create(
                user=user,
                nom=form.cleaned_data['nom'],
                prenom=form.cleaned_data['prenom'],
                email=form.cleaned_data['email'],
                tel=form.cleaned_data['tel'],
                adresse=form.cleaned_data['adresse'],
            )
            return redirect('login')
    else:
        form = ClientRegisterForm()
    return render(request, 'gestion/register_client.html', {'form': form})


@login_required
def dashboard_client(request):
    if request.user.role != 'client':
        return redirect('dashboard')

    commandes_en_attente = Commande.objects.filter(client=request.user, statut='en_attente').count()
    commandes_en_cours = Commande.objects.filter(client=request.user, statut='en_cours').count()
    commandes_livrees = Commande.objects.filter(client=request.user, statut='livree').count()

    # DEBUG: Show user type and role in the template
    user_type = type(request.user).__name__
    user_role = getattr(request.user, 'role', 'NO ROLE FIELD')
    
    return render(request, 'gestion/dashboard_client.html', {
        'commandes_en_attente': commandes_en_attente,
        'commandes_en_cours': commandes_en_cours,
        'commandes_livrees': commandes_livrees,
        'debug_user_type': user_type,
        'debug_user_role': user_role,
    })


@login_required
def modifier_profil_client(request):
    try:
        client = Client.objects.get(user=request.user)
    except Client.DoesNotExist:
        # Assuming request.user is an instance of CustomUser as defined in Client model
        client = Client.objects.create(user=request.user)
        messages.info(request, "Votre profil client vient d'être initialisé. Veuillez compléter vos informations.")
    
    if request.method == 'POST':
        # Get new values, fall back to existing if not provided in POST or if empty string
        new_nom = request.POST.get('nom') if request.POST.get('nom') else client.nom
        new_prenom = request.POST.get('prenom') if request.POST.get('prenom') else client.prenom
        new_email = request.POST.get('email') if request.POST.get('email') else client.email
        new_tel = request.POST.get('tel') if request.POST.get('tel') else client.tel
        new_adresse = request.POST.get('adresse') if request.POST.get('adresse') else client.adresse

        # Update Client profile
        client.nom = new_nom
        client.prenom = new_prenom
        client.email = new_email
        client.tel = new_tel
        client.adresse = new_adresse
        client.save()

        # Update CustomUser's first_name and last_name
        user = request.user
        if isinstance(user, CustomUser): # Make sure it's the correct user model
            user.first_name = new_prenom # prenom is first_name
            user.last_name = new_nom     # nom is last_name
            user.save()
            
        messages.success(request, "Profil mis à jour avec succès !")
        return redirect('dashboard_client') 
    
    return render(request, 'gestion/modifier_profil.html', {'client': client})

@login_required
def supprimer_produit(request, id):
    produit = get_object_or_404(Produit, id=id)
    produit.delete()
    return redirect('produits')


# PRODUITS (CLIENT)
@login_required
def produits_client(request):
    produits = Produit.objects.all()
    return render(request, 'gestion/produits_client.html', {'produits': produits})


@login_required
def commander_produit(request, produit_id):
    produit = get_object_or_404(Produit, id=produit_id)
    if request.method == 'POST':
        quantite = request.POST.get('quantite')
        try:
            quantite = int(quantite)
            if quantite <= 0:
                messages.error(request, "La quantité doit être un nombre positif.")
            elif quantite > produit.quantite:
                messages.error(request, f"Quantité demandée ({quantite}) indisponible. Stock actuel : {produit.quantite}.")
            else:
                Commande.objects.create(
                    client=request.user, 
                    produit=produit,
                    quantite=quantite
                )
                # Optionnel : Mettre à jour la quantité du produit (dépend de la logique métier)
                # produit.quantite -= quantite
                # produit.save()
                messages.success(request, f"{quantite} x {produit.designation} ajouté(s) à votre commande.")
                return redirect('produits_client') # ou vers 'mes_commandes'
        except ValueError:
            messages.error(request, "Veuillez entrer une quantité valide.")
    return render(request, 'gestion/client/commander_produit.html', {'produit': produit})

@login_required
def mes_commandes(request):
    commandes = Commande.objects.filter(client=request.user).order_by('-date_commande')
    return render(request, 'gestion/client/mes_commandes.html', {'commandes': commandes})

# FOURNISSEUR PERMISSION DECORATOR
def fournisseur_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, "Veuillez vous connecter pour accéder à cette page.")
            return redirect('login')
        if request.user.role != 'fournisseur':
            messages.error(request, "Vous n'avez pas les permissions nécessaires pour accéder à cette page.")
            # Redirect to their default dashboard based on role, or a generic one
            if request.user.role == 'client':
                return redirect('dashboard_client')
            else: # admin or other roles
                return redirect('dashboard') 
        return view_func(request, *args, **kwargs)
    return _wrapped_view

# FOURNISSEUR INTERFACE VIEWS

@login_required
@fournisseur_required
def fournisseur_dashboard(request):
    fournisseur_profile, created = Fournisseur.objects.get_or_create(user=request.user)
    livraisons_count = Livraison.objects.filter(fournisseur=fournisseur_profile).count()
    propositions_en_attente_count = ProduitPropose.objects.filter(fournisseur=fournisseur_profile, statut='en_attente').count()
    context = {
        'fournisseur_profile': fournisseur_profile,
        'livraisons_count': livraisons_count,
        'propositions_en_attente_count': propositions_en_attente_count,
        'page_title': 'Tableau de Bord Fournisseur'
    }
    return render(request, 'gestion/fournisseur/dashboard.html', context)

@login_required
@fournisseur_required
def fournisseur_profil(request):
    # Ensure Fournisseur profile exists or create one if user is 'fournisseur'
    fournisseur_profile, created = Fournisseur.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = FournisseurProfileForm(request.POST, instance=fournisseur_profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Votre profil a été mis à jour avec succès.')
            return redirect('fournisseur_profil')
    else:
        form = FournisseurProfileForm(instance=fournisseur_profile)
    context = {
        'form': form,
        'page_title': 'Mon Profil Fournisseur'
    }
    return render(request, 'gestion/fournisseur/profil.html', context)

@login_required
@fournisseur_required
def fournisseur_livraisons_list(request):
    fournisseur_profile = get_object_or_404(Fournisseur, user=request.user)
    livraisons = Livraison.objects.filter(fournisseur=fournisseur_profile).order_by('-date_livraison')
    context = {
        'livraisons': livraisons,
        'page_title': 'Mes Livraisons'
    }
    return render(request, 'gestion/fournisseur/livraisons_list.html', context)

@login_required
@fournisseur_required
def fournisseur_ajouter_livraison(request):
    fournisseur_profile = get_object_or_404(Fournisseur, user=request.user)
    if request.method == 'POST':
        form = LivraisonForm(request.POST)
        if form.is_valid():
            livraison = form.save(commit=False)
            livraison.fournisseur = fournisseur_profile
            livraison.statut = 'livree' # Assuming direct delivery, adjust if confirmation needed
            livraison.date_livraison = timezone.now() # Record actual delivery time
            livraison.date_commande = timezone.now() # Set the order date to now
            livraison.quantite = livraison.quantite_livree  # Set quantite field to match quantite_livree
            
            # Set all database fields that exist but aren't in Django model
            livraison.commentaire_retard = '' # Empty string for now
            livraison.save()

            # Update stock
            produit_livre = livraison.produit
            quantite_livree = livraison.quantite_livree

            # 1. Update Produit.quantite (overall available stock)
            Produit.objects.filter(pk=produit_livre.pk).update(quantite=F('quantite') + quantite_livree)
            
            # 2. Get or create main Stock entry if it doesn't exist
            # The Stock model is a location/warehouse, not directly linked to products
            stock_principal, created = Stock.objects.get_or_create(
                nom="Stock Principal",
                defaults={'emplacement': "Entrepôt principal"}
            )
            
            # 3. Record the stock movement
            # MouvementStock tracks products entering or leaving a stock location

            # Create MouvementStock entry
            MouvementStock.objects.create(
                stock=stock_principal, 
                produit=produit_livre,
                quantite_entree=quantite_livree,
                date=timezone.now(),
                # Create an implicit description through the __str__ method
            )

            messages.success(request, f'Livraison du produit "{produit_livre.designation}" enregistrée.')
            return redirect('fournisseur_livraisons_list')
    else:
        form = LivraisonForm()
        # Optionally, filter product choices in the form if needed, e.g., products supplied by this fournisseur
        # form.fields['produit'].queryset = Produit.objects.filter(fournisseur=fournisseur_profile) # If Produit has FK to Fournisseur

    context = {
        'form': form,
        'page_title': 'Enregistrer une Nouvelle Livraison'
    }
    return render(request, 'gestion/fournisseur/ajouter_livraison.html', context)

@login_required
@fournisseur_required
def fournisseur_propositions_list(request):
    fournisseur_profile = get_object_or_404(Fournisseur, user=request.user)
    propositions = ProduitPropose.objects.filter(fournisseur=fournisseur_profile).order_by('-date_proposition')
    context = {
        'propositions': propositions,
        'page_title': 'Mes Propositions de Produits'
    }
    return render(request, 'gestion/fournisseur/propositions_list.html', context)

@login_required
@fournisseur_required
def fournisseur_ajouter_proposition(request):
    fournisseur_profile = get_object_or_404(Fournisseur, user=request.user)
    if request.method == 'POST':
        form = ProduitProposeForm(request.POST, request.FILES)
        if form.is_valid():
            proposition = form.save(commit=False)
            proposition.fournisseur = fournisseur_profile
            proposition.statut = 'en_attente' # Default status
            proposition.save()
            messages.success(request, f'Proposition pour "{proposition.nom_produit_propose}" soumise avec succès.')
            return redirect('fournisseur_propositions_list')
    else:
        form = ProduitProposeForm()
    context = {
        'form': form,
        'page_title': 'Proposer un Nouveau Produit'
    }
    return render(request, 'gestion/fournisseur/ajouter_proposition.html', context)


def admin_commandes(request):
    commandes = Commande.objects.select_related('client', 'produit').all().order_by('-date_commande')
    return render(request, 'gestion/admin_commandes.html', {'commandes': commandes})


def marquer_en_attente(request, commande_id):
    commande = get_object_or_404(Commande, pk=commande_id)
    commande.statut = 'en_attente'
    commande.save()
    return redirect('admin_commandes')

def marquer_en_cours(request, commande_id):
    commande = get_object_or_404(Commande, pk=commande_id)
    commande.statut = 'en_cours'
    commande.save()
    return redirect('admin_commandes')

def marquer_livree(request, commande_id):
    commande = get_object_or_404(Commande, pk=commande_id)
    commande.statut = 'livree'
    commande.save()
    return redirect('admin_commandes')
