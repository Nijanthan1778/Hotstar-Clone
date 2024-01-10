from flask import Flask,render_template,request,url_for,redirect,session,flash,get_flashed_messages
import requests,pymongo
from bson import ObjectId
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
from wtforms import StringField,IntegerField,PasswordField,SubmitField,SelectField
from wtforms.validators import InputRequired,ValidationError,Length,EqualTo
from flask_login import LoginManager,UserMixin,current_user,login_user,logout_user,login_required
from flask_bcrypt import Bcrypt
from flask_wtf import FlaskForm

app=Flask(__name__)
app.secret_key="key"

login_manager=LoginManager()
login_manager.init_app(app)
bcrypt=Bcrypt(app)

api_key='5d371ca58392c076e2612fe7409cac65'

username=0
movielist=0
tvshowlist=0
main_language="ta"
movies_dict={}
tvshows_dict={}

uri = "mongodb+srv://nijanthanvp:1778n2001@cluster0.m1v7uio.mongodb.net/?retryWrites=true&w=majority"
client = MongoClient(uri, server_api=ServerApi('1'))
# client=pymongo.MongoClient("mongodb://localhost:27017")
db=client["hotstar_clone"]



class Register(UserMixin):
   def __init__(self,username,mobile_no,language):
      self.username=username
      self.mobile_no=mobile_no
      self.language=language
      self.movie_watchlist=[]
      self.tvshow_watchlist=[]
      self.hashed_password=""

   @property
   def password(self):
      return self.hashed_password   
   
   @password.setter
   def password(self,password_to_hash):
    self.hashed_password=bcrypt.generate_password_hash(password_to_hash).decode("utf-8")


class RegisterForm(FlaskForm):
      def validate_mobile_no(self,mobile_no_to_validate):
         col=db["users"]
         user=col.find_one({"mobile_no":mobile_no_to_validate.data})
         if user:
            raise ValidationError("User already Exists ")
         
      user_name=StringField("Username",validators=[InputRequired(),Length(min=5,max=30)])
      mobile_no=IntegerField("Mobile No",validators=[InputRequired()])
      options=[("en","English"),("ta","Tamil"),("hi","Hindi"),("te","Telugu"),("ml","Malayalam"),("kn","Kannada")]
      language=SelectField("Language",validators=[InputRequired()],choices=options)
      password=PasswordField("Create Password",validators=[InputRequired(),Length(min=5,max=15)])
      confirm_password=PasswordField("Confirm Password",validators=[EqualTo("password")])
      submit=SubmitField("Continue")  

class Login(UserMixin):
   def __init__(self,user_data):
      self.id=user_data["_id"]
      self.user_name=user_data["username"]
      self.mobile_no=user_data["mobile_no"]
      self.language=user_data["language"]
      self.movie_watchlist=[]
      self.tvshow_watchlist=[]


class LoginForm(FlaskForm):
   def validate_mobile_no(self,mobile_no_to_validate):
      col=db["users"]
      user=col.find_one({"mobile_no":mobile_no_to_validate.data})
      if not user:
         raise ValidationError("User not found")
      else:        
         if not bcrypt.check_password_hash(user["hashed_password"],self.password.data):
            raise ValidationError("Incorrect Password")
         
   mobile_no=IntegerField("Mobile No",validators=[InputRequired()])
   password=PasswordField("Password",[InputRequired()])
   submit=SubmitField("Login")
        

@login_manager.user_loader
def load_user(userId):
   col=db["users"]
   data=col.find_one({"_id":ObjectId(userId)})   
   if data:
      return Login(data)  
   return None   

@app.route("/",methods=["POST","GET"])
def home():
  
    #######for getting latest movies###########
    params_latest={
         "api_key":api_key,
         "region":"IN",
         "language":main_language,
         "with_original_language": main_language,  

    }
    url_latest=f'https://api.themoviedb.org/3/movie/now_playing'
    res_latest=requests.get(url_latest,params=params_latest)
    if res_latest.status_code==200:
            data_latest=res_latest.json()["results"]
            movies_dict.update({"latest_movies":data_latest})
        

     
    #######for getting popular movies###########
    params_popular={
         "api_key":api_key,
         "region":"IN",
         'with_original_language': main_language,  
    }
    url_popular="https://api.themoviedb.org/3/movie/popular"
    res_popular=requests.get(url_popular,params=params_popular)
    if res_popular.status_code==200:
         data_popular=res_popular.json()["results"]
         movies_dict.update({"popular_movies":data_popular})

         
    #######for getting popular tvshows###########
    params = {
    'api_key': api_key,
    'region': 'IN',  
    'with_original_language': main_language  
     }
    url_popular_tvshows=f'https://api.themoviedb.org/3/discover/tv'
    res_popular_tvshows=requests.get(url_popular_tvshows,params=params)
    if res_popular_tvshows.status_code==200:
         data_popular_tvshows=res_popular_tvshows.json()["results"]
         tvshows_dict.update({"popular_tvshows":data_popular_tvshows})
      
           
         

    #######for getting upcoming movies###########
    params_upcoming={
         "api_key":api_key,
         "region":"IN",
         'with_original_language': main_language,  
    }
    url_upcoming_movies=f'https://api.themoviedb.org/3/movie/upcoming'
    res_upcoming_movies=requests.get(url_upcoming_movies,params=params_upcoming)
    if res_upcoming_movies.status_code==200:
         data_upcoming_movies=res_upcoming_movies.json()
         upcoming_movies_list=[]

         for i in data_upcoming_movies["results"]:
              if i["poster_path"]:
               upcoming_movies_list.append(i)
         movies_dict.update({"upcoming_movies":upcoming_movies_list})
         


    #######for getting cartoon movies##########
    params_cartoon={
          'api_key':api_key,
          'with_genres':16,
          'region':'IN',
    }  
    url_cartoons=f'https://api.themoviedb.org/3/discover/movie'
    res_cartoon=requests.get(url_cartoons,params=params_cartoon)
    data_cartoon=res_cartoon.json()["results"]
    movies_dict.update({"cartoon_movies":data_cartoon})
    

    return render_template("home.html",latest=movies_dict["latest_movies"],
                                       popular=movies_dict["popular_movies"],
                                       popular_tvshows=tvshows_dict["popular_tvshows"],
                                       upcoming_movies=movies_dict["upcoming_movies"],
                                       cartoons=movies_dict["cartoon_movies"],
                                       username=username,
                                       movielist=movielist,
                                       tvshowlist=tvshowlist)

movieyoutubeId=0
tvyoutubeId=0
@app.route("/home2/<string:category>/<string:id>",methods=["POST","GET"])
def home2(category,id):
     if category=="popular_tvshows":
        url_tvshow=f'https://api.themoviedb.org/3/tv/{id}'
        params_tvshow={
         'api_key':api_key,
         'with_original_language': main_language,
         'region': 'IN',  
     }
        res_tvshow=requests.get(url_tvshow,params=params_tvshow)
        data_tvshow=res_tvshow.json()

        ###for getting tvshow youtubeId
        url_playtv=f'https://api.themoviedb.org/3/tv/{id}/videos?api_key={api_key}'    
        res_playtv=requests.get(url_playtv)
        if res_playtv.status_code==200:
         data_playtv = res_playtv.json()
         if data_playtv["results"]:
          global tvyoutubeId
          tvyoutubeId=data_playtv["results"][0]['key']
         else:   
          tvyoutubeId=0 
        else:
          tvyoutubeId=0   
           

        ###for geeting tv show seasons
        url_season=f'https://api.themoviedb.org/3/tv/{id}?api_key={api_key}&language=en-US'
        res_season=requests.get(url_season)
        if res_season.status_code==200:
         data_season=res_season.json()
         seasons=data_season["number_of_seasons"]
         season_list=[]
    

         ###for getting tv show episodes
         for i in range(1,int(seasons)+1):
           res_episode=requests.get(f'https://api.themoviedb.org/3/tv/{id}/season/{i}?api_key={api_key}&language=en-US')
           if res_episode.status_code==200:
            data_episode=res_episode.json()["episodes"]
            season_list.append(data_episode) 

         return render_template("home2.html",
                                d=data_tvshow,
                                season_list=season_list,
                                seasons=int(len(season_list)),
                                category="popular_tvshows",
                                youtubeId=tvyoutubeId,
                                username=username)  
      
   
     url_movie=f'https://api.themoviedb.org/3/movie/{id}'
     params_movie={
         'api_key':api_key,
         'with_original_language': main_language,
         'region': 'IN',  
     }
     res_movie=requests.get(url_movie,params=params_movie)
     data_movie=res_movie.json()

     ###for getting movie youtubeId
     url_playmovie = f'https://api.themoviedb.org/3/movie/{id}?api_key={api_key}&append_to_response=videos'
     res_playmovie = requests.get(url_playmovie)
     if res_playmovie.status_code == 200:
          data_playmovie = res_playmovie.json()
          if 'videos' in data_playmovie and 'results' in data_playmovie['videos'] and data_playmovie['videos']['results']:
           youtube_trailer_id = data_playmovie['videos']['results'][0]['key']
           global movieyoutubeId
           movieyoutubeId=youtube_trailer_id
        
          else:
           movieyoutubeId=0    
     else:
        movieyoutubeId=0       
     return render_template("home2.html",d=data_movie,category="category",youtubeId=movieyoutubeId,username=username)


@app.route("/movies",methods=["POST","GET"])
def movies():  

    def get_movies(genre,key):
       url= f'https://api.themoviedb.org/3/discover/movie'
       params={
          'api_key': api_key,
          'with_original_language': main_language, 
          'with_genres': genre,  
          'region': 'IN',  
       }
       res=requests.get(url,params=params)
       if res.status_code==200:
          data=res.json()["results"]
          movies_dict.update({key:data})

    get_movies("18","sport_movies")   
    get_movies("10749","love_movies")
    get_movies("878","science_movies")
    get_movies("53","thriller_movies")   
 
    return render_template("movies.html",latest=movies_dict["latest_movies"],
                                         popular=movies_dict["popular_movies"],
                                         thriller_movies=movies_dict["thriller_movies"],
                                         upcoming_movies=movies_dict["upcoming_movies"],
                                         love=movies_dict["love_movies"],
                                         science=movies_dict["science_movies"],
                                         sports=movies_dict["sport_movies"],
                                         username=username,
                                         movielist=movielist,
                                         )



@app.route("/tvshows",methods=["POST","GET"])
def tvshows():
    ###for getting bigg boss shows
    params_bigboss={
            "api_key":api_key,
            "query":"bigg boss",
            "region":"IN",
            "page":1,   
        }
    url_biggboss=f'https://api.themoviedb.org/3/search/tv'
    res_biggboss=requests.get(url_biggboss,params=params_bigboss)
    if res_biggboss.status_code==200:
       data_biggboss=res_biggboss.json()["results"]
       tvshows_dict.update({"biggboss_shows":data_biggboss})

        


    ###for getting reality shows
    params_reality= {
    'api_key': api_key,
    'with_genres':'10764',
    'region': 'IN', 
    'language':main_language,
     }
    url_reality_shows=f'https://api.themoviedb.org/3/discover/tv'
    res_reality_shows=requests.get(url_reality_shows,params=params_reality)
    if res_reality_shows.status_code==200:
     data_reality=res_reality_shows.json()["results"]
     tvshows_dict.update({"reality_shows":data_reality})

    ###for getting recommonded shows
    params_recommonded= {
    'api_key': api_key,
    'with_network':'2739',
    'region': 'IN', 
     }
    url_recommonded_shows=f'https://api.themoviedb.org/3/discover/tv'
    res_recommonded_shows=requests.get(url_recommonded_shows,params=params_recommonded)
    if res_recommonded_shows.status_code==200:
     data_recommonded=res_recommonded_shows.json()["results"]
     tvshows_dict.update({"recommonded_shows":data_recommonded})

 
  
    return render_template("tvshows.html",d=tvshows_dict["biggboss_shows"],
                           popular_tvshows=tvshows_dict["popular_tvshows"],
                           reality_shows=tvshows_dict["reality_shows"],
                           recommonded_shows=tvshows_dict["recommonded_shows"],
                           username=username,
                           tvshowlist=tvshowlist)

data_search=""
data1_search=""
@app.route("/search",methods=["POST","GET"])
def search():
    if request.method=="POST":
        name=request.form.get("name")
        tvshow=request.form.get("tvshow")
        if name:
         params_search={
            "api_key":api_key,
            "query":name,
            "region":"IN",
            "page":1,
            "with_original_language":main_language,   
        }
         url_search=f'https://api.themoviedb.org/3/search/movie'
         res_search=requests.get(url_search,params=params_search)
         global data_search
         data_search=res_search.json()["results"]
         print(data_search)
         return render_template("search.html",d1=data_search,
                                              movie=name,
                                              category="category",
                                              username=username,
                                              watch_list=movielist,
                                              category2="movie") 

        if tvshow:
          params_tvshow={
            "api_key":api_key,
            "query":tvshow,
            "region":"IN",
            "page":1,
            "with_original_language":main_language,    
        }
          url_tvshow=f'https://api.themoviedb.org/3/search/tv'
          res_tvshow=requests.get(url_tvshow,params=params_tvshow)
          global data1_search
          data1_search=res_tvshow.json()["results"]
          return render_template("search.html",d1=data1_search,  
                                               tv_show=tvshow,
                                               category="popular_tvshows",
                                               username=username,
                                               watch_list=tvshowlist,
                                               category2="tvshow") 
    return redirect(url_for("home"))  


@app.route("/viewall/<string:category>",methods=["POST","GET"])
def viewall(category):
   
   for key,value in movies_dict.items():
      if key==category:
         return render_template("viewall.html",
                                d=value,
                                category="category",
                                category2="movie",
                                username=username,
                                watch_list=movielist)
      
   for key,value in tvshows_dict.items():
      if key==category:
         return render_template("viewall.html",
                                d=value,
                                category="popular_tvshows",
                                category2="tvshow",
                                username=username,
                                watch_list=tvshowlist)   
         
   return render_template("viewall.html",d=movies_dict["latest_movies"])   
   


@app.route("/login",methods=["POST","GET"])
def login():
   form=LoginForm()
   if request.method=="POST":
      if form.validate_on_submit():   
         mobile_no=form.mobile_no.data
         password=form.password.data
         col=db["users"]
         data=col.find_one({"mobile_no":mobile_no})
         if data and bcrypt.check_password_hash(data["hashed_password"],password):
            user_to_login=Login(data)
            login_user(user_to_login)
            global username
            username=current_user.user_name
            global userId
            userId=current_user.id
            global movielist
            movielist=current_user.movie_watchlist

            global tvshowlist
            tvshowlist=current_user.tvshow_watchlist

            global main_language
            main_language=current_user.language
            flash(f"Logged in as {username}","success")
            return redirect(url_for("home"))
      if form.errors !={}:
          for err_msg in form.errors.values():
            flash(f"{err_msg}","warning")  
   return render_template("login.html",form=form)     
 
@app.route("/subscribe",methods=["POST","GET"])
def subscribe():
   col=db["users"]
   form=RegisterForm()
   if request.method=="POST":
      if form.validate_on_submit():
        print("yes")
        user_name=form.user_name.data
        mobile_no=form.mobile_no.data
        language=form.language.data
        print(language)
        password=form.password.data
        new_user=Register(user_name,mobile_no,language)   
        new_user.password=password
        col=db["users"]
        col.insert_one(new_user.__dict__)

        user_to_login=col.find_one({"username":user_name,"mobile_no":mobile_no,"language":language})
        new_user_login=Login(user_to_login)
        login_user(new_user_login)

        global username
        username=current_user.user_name

        global userId
        userId=current_user.id

        global movielist
        movielist=current_user.movie_watchlist

        global tvshowlist
        tvshowlist=current_user.tvshow_watchlist

        global main_language
        main_language=current_user.language
        flash(f"Logged in as {user_name}","success")
        return redirect(url_for("home"))
      if form.errors !={}:
          for err_msg in form.errors.values():
            flash(f"{err_msg}","warning") 
   return render_template("subscribe.html",form=form)  

@app.route("/logout")
@login_required
def logout():
   logout_user()
   global userId
   userId=0
   global username
   username=0
   global movielist
   movielist=0
   global tvshowlist
   tvshowlist=0
   global main_language
   main_language="ta"
   flash("Logged out successfully","success")
   return redirect(url_for('home'))


@app.route("/watchlist",methods=["POST","GET"])
def watchlist():
   col=db["users"]
   if username:
    if request.method=="POST":
     data=request.json
   
     
     if data["category"]=="movie":
       if data["action"]=="add":
        col.update_one({"_id":ObjectId(userId)},{"$push":{"movie_watchlist":data["id"]}})
        data2=col.find_one({"_id":ObjectId(userId)})
        global movielist
        movielist=data2["movie_watchlist"]

       if data["action"]=="remove":
        col.update_one({"_id":ObjectId(userId)},{"$pull":{"movie_watchlist":data["id"]}})
        data2=col.find_one({"_id":ObjectId(userId)})
        movielist=data2["movie_watchlist"]


     if data["category"]=="tvshow":
       if data["action"]=="add" :
        col.update_one({"_id":ObjectId(userId)},{"$push":{"tvshow_watchlist":data["id"]}})
        data2=col.find_one({"_id":ObjectId(userId)})
        global tvshowlist
        tvshowlist=data2["tvshow_watchlist"]

       if data["action"]=="remove" :
        col.update_one({"_id":ObjectId(userId)},{"$pull":{"tvshow_watchlist":data["id"]}}) 
        data2=col.find_one({"_id":ObjectId(userId)})
        tvshowlist=data2["tvshow_watchlist"]
        
   return redirect(url_for("home"))

@app.route("/user_watchlist")
def user_watchlist():
   col=db["users"]
   data=col.find_one({"_id":ObjectId(userId)})
   data1=data["movie_watchlist"]
   data2=data["tvshow_watchlist"]
   
   movieList=[]
   tvshowList=[]
   for i in data1:
    url_movie=f'https://api.themoviedb.org/3/movie/{i}'
    params_movie={
         'api_key':api_key,
         'with_original_language': main_language,
         'region': 'IN',  
     }
    res_movie=requests.get(url_movie,params=params_movie)
    data_movie=res_movie.json()
    movieList.append(data_movie)

   for i in data2:
       url_tvshow=f'https://api.themoviedb.org/3/tv/{i}'
       params_tvshow={
         'api_key':api_key,
         'with_original_language': main_language,
         'region': 'IN',  
       }
       res_tvshow=requests.get(url_tvshow,params=params_tvshow)
       data_tvshow=res_tvshow.json()
       tvshowList.append(data_tvshow)
   
   return render_template("user_watchlist.html",d1=movieList,
                          d2=tvshowList,
                          username=username,
                          movielist=data1,
                          tvshowlist=data2
                          )
   
 

 

if "__main__"==__name__:
    app.run(debug=True)
      

